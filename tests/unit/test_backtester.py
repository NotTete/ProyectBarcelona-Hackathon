"""Unit tests for Backtester._compute_metrics and aggregate logic."""

import pytest
from unittest.mock import patch

from src.backtester import Backtester
from src.experiments.base import Experiment, Portfolio


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _equal_portfolio(n: int = 50, amount: float = 20_000.0) -> Portfolio:
    """50 stocks * $20k = exactly $1M. Passes PortfolioValidator."""
    return Portfolio(
        allocations={f"STK{i:02d}": amount for i in range(n)},
        total=amount * n,
        num_stocks=n,
        metadata={},
    )


def _skewed_portfolio() -> Portfolio:
    """One giant position (755k), 49 minimum (5k each). Tests concentration metrics."""
    allocs = {f"STK{i:02d}": 5_000.0 for i in range(49)}
    allocs["BIG"] = 755_000.0  # 1_000_000 - 49 * 5_000
    return Portfolio(
        allocations=allocs,
        total=1_000_000.0,
        num_stocks=50,
        metadata={},
    )


class FakeExperiment(Experiment):
    name = "fake"
    version = "0.1"
    data_sources = []

    def __init__(self, portfolio: Portfolio):
        self._portfolio = portfolio

    def run(self) -> Portfolio:
        return self._portfolio


# ---------------------------------------------------------------------------
# _compute_metrics
# ---------------------------------------------------------------------------

class TestComputeMetrics:
    def setup_method(self):
        self.bt = Backtester(FakeExperiment(_equal_portfolio()), num_runs=1)

    def test_num_stocks(self):
        m = self.bt._compute_metrics(_equal_portfolio(50))
        assert m["num_stocks"] == 50

    def test_total_invested(self):
        m = self.bt._compute_metrics(_equal_portfolio(50, 20_000.0))
        assert m["total_invested"] == pytest.approx(1_000_000.0)

    def test_mean_per_stock_equal_weight(self):
        m = self.bt._compute_metrics(_equal_portfolio(50, 20_000.0))
        assert m["mean_per_stock"] == pytest.approx(20_000.0)

    def test_stdev_zero_for_equal_weight(self):
        m = self.bt._compute_metrics(_equal_portfolio(50, 20_000.0))
        assert m["stdev_per_stock"] == pytest.approx(0.0, abs=1e-6)

    def test_top10_concentration_equal_weight(self):
        """50 equal stocks → top-10 = exactly 20% of total."""
        m = self.bt._compute_metrics(_equal_portfolio(50, 20_000.0))
        assert m["top_10_concentration_pct"] == pytest.approx(20.0)

    def test_largest_position_skewed(self):
        m = self.bt._compute_metrics(_skewed_portfolio())
        assert m["largest_position"] == pytest.approx(755_000.0)

    def test_largest_position_ticker_skewed(self):
        m = self.bt._compute_metrics(_skewed_portfolio())
        assert m["largest_position_ticker"] == "BIG"

    def test_top10_concentration_skewed(self):
        """BIG alone is 75.5%; top-10 must be >= 75.5%."""
        m = self.bt._compute_metrics(_skewed_portfolio())
        assert m["top_10_concentration_pct"] > 75.0

    def test_stdev_nonzero_for_skewed(self):
        m = self.bt._compute_metrics(_skewed_portfolio())
        assert m["stdev_per_stock"] > 0

    def test_single_stock_stdev_is_zero(self):
        """statistics.stdev requires ≥2 values; single-stock falls back to 0."""
        p = Portfolio(
            allocations={"SOLO": 1_000_000.0},
            total=1_000_000.0,
            num_stocks=1,
            metadata={},
        )
        m = self.bt._compute_metrics(p)
        assert m["stdev_per_stock"] == 0.0

    def test_returns_all_expected_keys(self):
        m = self.bt._compute_metrics(_equal_portfolio())
        expected = {
            "num_stocks", "total_invested", "mean_per_stock", "stdev_per_stock",
            "top_10_concentration_pct", "largest_position", "largest_position_ticker",
        }
        assert set(m.keys()) == expected


# ---------------------------------------------------------------------------
# Backtester.run — result shape and aggregate logic
# ---------------------------------------------------------------------------

def _patched_run(exp: FakeExperiment, num_runs: int = 2, force_rerun: bool = True):
    """Helper: run backtester with cache mocked out."""
    with (
        patch("src.backtester.ExperimentCache.list_runs", return_value=[]),
        patch("src.backtester.ExperimentCache.save_run"),
        patch("src.backtester.ExperimentCache.save_test_results"),
    ):
        return Backtester(exp, num_runs=num_runs).run(force_rerun=force_rerun)


class TestBacktesterRun:
    def test_result_has_experiment_name(self):
        exp = FakeExperiment(_equal_portfolio())
        exp.name = "my_exp"
        results = _patched_run(exp)
        assert results["experiment"] == "my_exp"

    def test_result_has_num_runs(self):
        results = _patched_run(FakeExperiment(_equal_portfolio()), num_runs=3)
        assert results["num_runs"] == 3

    def test_aggregates_contain_mean_keys(self):
        results = _patched_run(FakeExperiment(_equal_portfolio()))
        agg = results["aggregates"]
        assert "mean_total_invested" in agg
        assert "mean_num_stocks" in agg
        assert "mean_top_10_concentration_pct" in agg

    def test_aggregates_contain_stdev_keys(self):
        results = _patched_run(FakeExperiment(_equal_portfolio()))
        agg = results["aggregates"]
        assert "stdev_total_invested" in agg
        assert "stdev_num_stocks" in agg

    def test_runs_list_has_correct_length(self):
        results = _patched_run(FakeExperiment(_equal_portfolio()), num_runs=3)
        assert len(results["runs"]) == 3

    def test_runs_not_cached_when_force_rerun(self):
        results = _patched_run(FakeExperiment(_equal_portfolio()), force_rerun=True)
        assert all(not r["cached"] for r in results["runs"])

    def test_mean_total_invested_correct(self):
        results = _patched_run(FakeExperiment(_equal_portfolio(50, 20_000.0)))
        assert results["aggregates"]["mean_total_invested"] == pytest.approx(1_000_000.0)


class TestBacktesterCacheHit:
    def test_cached_run_not_reexecuted(self):
        p = _equal_portfolio()
        cached_data = {
            "portfolio": {
                "allocations": p.allocations,
                "total": p.total,
                "num_stocks": p.num_stocks,
                "metadata": {},
            },
            "metrics": {
                "num_stocks": 50, "total_invested": 1_000_000.0,
                "mean_per_stock": 20_000.0, "stdev_per_stock": 0.0,
                "top_10_concentration_pct": 20.0, "largest_position": 20_000.0,
                "largest_position_ticker": "STK00",
            },
        }
        exp = FakeExperiment(p)
        bt = Backtester(exp, num_runs=1)

        with (
            patch("src.backtester.ExperimentCache.list_runs", return_value=[0]),
            patch("src.backtester.ExperimentCache.get_run", return_value=cached_data),
            patch("src.backtester.ExperimentCache.save_run") as mock_save,
            patch("src.backtester.ExperimentCache.save_test_results"),
        ):
            results = bt.run(force_rerun=False)

        mock_save.assert_not_called()
        assert results["runs"][0]["cached"] is True

    def test_force_rerun_ignores_cache(self):
        p = _equal_portfolio()
        exp = FakeExperiment(p)
        bt = Backtester(exp, num_runs=1)

        with (
            patch("src.backtester.ExperimentCache.list_runs", return_value=[0]),
            patch("src.backtester.ExperimentCache.save_run") as mock_save,
            patch("src.backtester.ExperimentCache.save_test_results"),
        ):
            results = bt.run(force_rerun=True)

        mock_save.assert_called_once()
        assert results["runs"][0]["cached"] is False


class TestBacktesterCallback:
    def test_callback_called_for_each_run(self):
        calls = []
        exp = FakeExperiment(_equal_portfolio())
        bt = Backtester(exp, num_runs=3)

        with (
            patch("src.backtester.ExperimentCache.list_runs", return_value=[]),
            patch("src.backtester.ExperimentCache.save_run"),
            patch("src.backtester.ExperimentCache.save_test_results"),
        ):
            bt.run(force_rerun=True, on_run_complete=lambda idx, cached: calls.append((idx, cached)))

        assert len(calls) == 3
        assert [idx for idx, _ in calls] == [0, 1, 2]

    def test_callback_receives_cached_false_for_new_runs(self):
        calls = []
        exp = FakeExperiment(_equal_portfolio())
        bt = Backtester(exp, num_runs=2)

        with (
            patch("src.backtester.ExperimentCache.list_runs", return_value=[]),
            patch("src.backtester.ExperimentCache.save_run"),
            patch("src.backtester.ExperimentCache.save_test_results"),
        ):
            bt.run(force_rerun=True, on_run_complete=lambda idx, cached: calls.append(cached))

        assert all(not cached for cached in calls)
