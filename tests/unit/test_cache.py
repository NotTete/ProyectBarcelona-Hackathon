"""Unit tests for ExperimentCache and PriceCache."""

import json
import pytest
from unittest.mock import patch
from pathlib import Path

from src.cache import ExperimentCache, PriceCache
from src.experiments.base import Portfolio


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_portfolio(n: int = 50, amount: float = 20_000.0) -> Portfolio:
    return Portfolio(
        allocations={f"STK{i:02d}": amount for i in range(n)},
        total=amount * n,
        num_stocks=n,
        metadata={"strategy": "test"},
    )


def _make_metrics() -> dict:
    return {
        "num_stocks": 50,
        "total_invested": 1_000_000.0,
        "mean_per_stock": 20_000.0,
        "stdev_per_stock": 0.0,
        "top_10_concentration_pct": 20.0,
        "largest_position": 20_000.0,
        "largest_position_ticker": "STK00",
    }


# ---------------------------------------------------------------------------
# ExperimentCache — save_run / get_run
# ---------------------------------------------------------------------------

class TestExperimentCacheRoundTrip:
    def test_save_and_get_returns_data(self, tmp_path):
        with patch("src.cache.CACHE_DIR", tmp_path):
            ExperimentCache.save_run("test_exp", 0, _make_portfolio(), _make_metrics())
            loaded = ExperimentCache.get_run("test_exp", 0)

        assert loaded is not None
        assert loaded["experiment"] == "test_exp"
        assert loaded["run_index"] == 0
        assert loaded["portfolio"]["total"] == 1_000_000.0
        assert loaded["metrics"]["num_stocks"] == 50

    def test_get_missing_returns_none(self, tmp_path):
        with patch("src.cache.CACHE_DIR", tmp_path):
            result = ExperimentCache.get_run("no_such_exp", 99)
        assert result is None

    def test_save_creates_parent_dirs(self, tmp_path):
        deep = tmp_path / "deep" / "nested"
        with patch("src.cache.CACHE_DIR", deep):
            ExperimentCache.save_run("exp", 0, _make_portfolio(), _make_metrics())
        assert (deep / "exp_run_0.json").exists()

    def test_saved_file_is_valid_json(self, tmp_path):
        with patch("src.cache.CACHE_DIR", tmp_path):
            ExperimentCache.save_run("exp", 0, _make_portfolio(), _make_metrics())
            raw = (tmp_path / "exp_run_0.json").read_text()
        data = json.loads(raw)
        assert "portfolio" in data
        assert "metrics" in data
        assert "timestamp" in data

    def test_get_run_includes_allocations(self, tmp_path):
        with patch("src.cache.CACHE_DIR", tmp_path):
            ExperimentCache.save_run("exp", 0, _make_portfolio(50, 20_000.0), _make_metrics())
            loaded = ExperimentCache.get_run("exp", 0)
        assert "STK00" in loaded["portfolio"]["allocations"]
        assert len(loaded["portfolio"]["allocations"]) == 50


# ---------------------------------------------------------------------------
# ExperimentCache — list_runs
# ---------------------------------------------------------------------------

class TestExperimentCacheListRuns:
    def test_lists_all_saved_runs(self, tmp_path):
        with patch("src.cache.CACHE_DIR", tmp_path):
            for i in range(3):
                ExperimentCache.save_run("multi", i, _make_portfolio(), _make_metrics())
            runs = ExperimentCache.list_runs("multi")
        assert runs == [0, 1, 2]

    def test_empty_when_no_runs(self, tmp_path):
        with patch("src.cache.CACHE_DIR", tmp_path):
            runs = ExperimentCache.list_runs("nonexistent")
        assert runs == []

    def test_does_not_list_other_experiments(self, tmp_path):
        with patch("src.cache.CACHE_DIR", tmp_path):
            ExperimentCache.save_run("exp_a", 0, _make_portfolio(), _make_metrics())
            ExperimentCache.save_run("exp_b", 0, _make_portfolio(), _make_metrics())
            runs = ExperimentCache.list_runs("exp_a")
        assert runs == [0]
        assert len(runs) == 1

    def test_returns_sorted_indices(self, tmp_path):
        with patch("src.cache.CACHE_DIR", tmp_path):
            for i in [4, 2, 0, 3, 1]:
                ExperimentCache.save_run("exp", i, _make_portfolio(), _make_metrics())
            runs = ExperimentCache.list_runs("exp")
        assert runs == [0, 1, 2, 3, 4]


# ---------------------------------------------------------------------------
# PriceCache
# ---------------------------------------------------------------------------

def _price_record(ticker: str = "AAPL", date: str = "2025-04-15") -> dict:
    return {
        "ticker": ticker,
        "date": date,
        "price": 175.50,
        "fetched_at": "2026-04-15T00:00:00",
        "source": "cala_knowledge_search",
        "raw_response": "The price was $175.50",
        "error": None,
    }


class TestPriceCache:
    def test_save_and_get(self, tmp_path):
        with patch.object(PriceCache, "PRICES_DIR", tmp_path):
            PriceCache.save(_price_record())
            loaded = PriceCache.get("AAPL", "2025-04-15")
        assert loaded is not None
        assert loaded["price"] == 175.50
        assert loaded["ticker"] == "AAPL"

    def test_get_missing_returns_none(self, tmp_path):
        with patch.object(PriceCache, "PRICES_DIR", tmp_path):
            result = PriceCache.get("ZZZZ", "2025-01-01")
        assert result is None

    def test_exists_true_after_save(self, tmp_path):
        with patch.object(PriceCache, "PRICES_DIR", tmp_path):
            PriceCache.save(_price_record())
            assert PriceCache.exists("AAPL", "2025-04-15") is True

    def test_exists_false_when_not_saved(self, tmp_path):
        with patch.object(PriceCache, "PRICES_DIR", tmp_path):
            assert PriceCache.exists("ZZZZ", "2025-01-01") is False

    def test_overwrite_updates_price(self, tmp_path):
        with patch.object(PriceCache, "PRICES_DIR", tmp_path):
            PriceCache.save(_price_record())
            updated = {**_price_record(), "price": 200.00}
            PriceCache.save(updated)
            loaded = PriceCache.get("AAPL", "2025-04-15")
        assert loaded["price"] == 200.00

    def test_different_tickers_dont_collide(self, tmp_path):
        with patch.object(PriceCache, "PRICES_DIR", tmp_path):
            PriceCache.save(_price_record("AAPL", "2025-04-15"))
            PriceCache.save(_price_record("MSFT", "2025-04-15"))
            aapl = PriceCache.get("AAPL", "2025-04-15")
            msft = PriceCache.get("MSFT", "2025-04-15")
        assert aapl["ticker"] == "AAPL"
        assert msft["ticker"] == "MSFT"
