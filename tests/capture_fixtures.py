"""
One-time script: run real experiment + validator to capture fixture data.

Usage:
    uv run python tests/capture_fixtures.py

Saves JSON files to tests/fixtures/ that are then used by test_cli.py
and test_portfolio.py. Re-run whenever the data shapes change.
"""

import json
import sys
import tempfile
from pathlib import Path

# Ensure project root is on path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.experiments.experiment_demo_simple import DemoSimpleExperiment
from src.backtester import Backtester
from src.cache import ExperimentCache
from src.config import TOTAL_BUDGET, MIN_STOCKS, MIN_PER_STOCK

FIXTURES_DIR = Path(__file__).parent / "fixtures"
FIXTURES_DIR.mkdir(exist_ok=True)


def capture_portfolio_valid():
    """Run real experiment once, save the Portfolio as fixture."""
    exp = DemoSimpleExperiment()
    portfolio = exp.run()

    data = {
        "allocations": portfolio.allocations,
        "total": portfolio.total,
        "num_stocks": portfolio.num_stocks,
        "metadata": portfolio.metadata,
    }
    path = FIXTURES_DIR / "portfolio_valid.json"
    path.write_text(json.dumps(data, indent=2))
    print(f"  ✓ portfolio_valid.json  ({portfolio.num_stocks} stocks, ${portfolio.total:,.0f})")
    return data


def capture_portfolio_invalid():
    """Build an invalid portfolio (too few stocks) as fixture."""
    # Only 10 stocks — violates MIN_STOCKS=50
    data = {
        "allocations": {f"STK{i:02d}": 100_000.0 for i in range(10)},
        "total": 1_000_000.0,
        "num_stocks": 10,
        "metadata": {"strategy": "invalid_test"},
    }
    path = FIXTURES_DIR / "portfolio_invalid.json"
    path.write_text(json.dumps(data, indent=2))
    print(f"  ✓ portfolio_invalid.json  (10 stocks — intentionally invalid)")
    return data


def capture_backtester_results(valid_portfolio_data: dict):
    """Run backtester with real experiment in temp cache dir, save results."""
    import unittest.mock as mock

    # Use temp dir so we don't pollute real cache
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        cache_dir = tmp_path / "cache"
        results_dir = tmp_path / "results"
        cache_dir.mkdir()
        results_dir.mkdir()

        with (
            mock.patch("src.cache.CACHE_DIR", cache_dir),
            mock.patch("src.cache.ExperimentCache._get_results_path",
                       side_effect=lambda name: results_dir / f"{name}_test_results.json"),
        ):
            exp = DemoSimpleExperiment()
            backtester = Backtester(exp, num_runs=2)
            results = backtester.run()

    path = FIXTURES_DIR / "backtester_results.json"
    path.write_text(json.dumps(results, indent=2))
    print(f"  ✓ backtester_results.json  ({results['num_runs']} runs)")
    return results


def capture_cached_run(valid_portfolio_data: dict):
    """Build a realistic cached_run.json fixture from real portfolio data."""
    from datetime import datetime

    # Simulate what ExperimentCache.save_run() would write
    allocations = valid_portfolio_data["allocations"]
    values = list(allocations.values())
    import statistics

    sorted_allocs = sorted(allocations.items(), key=lambda x: x[1], reverse=True)
    top10 = sum(v for _, v in sorted_allocs[:10])

    data = {
        "experiment": "fake_exp",
        "run_index": 0,
        "timestamp": datetime.utcnow().isoformat(),
        "portfolio": valid_portfolio_data,
        "metrics": {
            "num_stocks": valid_portfolio_data["num_stocks"],
            "total_invested": valid_portfolio_data["total"],
            "mean_per_stock": statistics.mean(values),
            "stdev_per_stock": statistics.stdev(values) if len(values) > 1 else 0,
            "top_10_concentration_pct": top10 / valid_portfolio_data["total"] * 100,
            "largest_position": sorted_allocs[0][1],
            "largest_position_ticker": sorted_allocs[0][0],
        },
    }
    path = FIXTURES_DIR / "cached_run.json"
    path.write_text(json.dumps(data, indent=2))
    print(f"  ✓ cached_run.json")
    return data


if __name__ == "__main__":
    print("Capturing fixtures from real experiment runs...\n")
    valid = capture_portfolio_valid()
    capture_portfolio_invalid()
    capture_backtester_results(valid)
    capture_cached_run(valid)
    print(f"\nAll fixtures written to {FIXTURES_DIR}/")
