import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional
from src.config import CACHE_DIR
from src.experiments.base import Portfolio


class ExperimentCache:
    """Cache for experiment runs and test results."""

    @staticmethod
    def _get_cache_path(experiment_name: str, run_index: int) -> Path:
        """Get cache file path for a specific run."""
        return CACHE_DIR / f"{experiment_name}_run_{run_index}.json"

    @staticmethod
    def _get_results_path(experiment_name: str) -> Path:
        """Get test results file path."""
        from src.config import RESULTS_DIR
        return RESULTS_DIR / f"{experiment_name}_test_results.json"

    @staticmethod
    def get_run(experiment_name: str, run_index: int) -> Optional[Dict[str, Any]]:
        """Load a cached experiment run.

        Returns:
            Cached run data or None if not found
        """
        cache_path = ExperimentCache._get_cache_path(experiment_name, run_index)
        if not cache_path.exists():
            return None
        with open(cache_path) as f:
            return json.load(f)

    @staticmethod
    def save_run(
        experiment_name: str,
        run_index: int,
        portfolio: Portfolio,
        metrics: Dict[str, Any]
    ) -> None:
        """Save an experiment run to cache.

        Args:
            experiment_name: Name of the experiment
            run_index: Run number (0-based)
            portfolio: Portfolio allocation
            metrics: Performance metrics for this run
        """
        cache_data = {
            "experiment": experiment_name,
            "run_index": run_index,
            "timestamp": datetime.utcnow().isoformat(),
            "portfolio": {
                "allocations": portfolio.allocations,
                "total": portfolio.total,
                "num_stocks": portfolio.num_stocks,
                "metadata": portfolio.metadata
            },
            "metrics": metrics
        }
        cache_path = ExperimentCache._get_cache_path(experiment_name, run_index)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        with open(cache_path, "w") as f:
            json.dump(cache_data, f, indent=2)

    @staticmethod
    def list_runs(experiment_name: str) -> list[int]:
        """List all cached runs for an experiment.

        Returns:
            List of run indices (0-based)
        """
        runs = []
        pattern = f"{experiment_name}_run_*.json"
        for path in CACHE_DIR.glob(pattern):
            run_index = int(path.stem.split("_")[-1])
            runs.append(run_index)
        return sorted(runs)

    @staticmethod
    def clear_experiment(experiment_name: str) -> None:
        """Delete all cached runs for an experiment."""
        for run_index in ExperimentCache.list_runs(experiment_name):
            cache_path = ExperimentCache._get_cache_path(experiment_name, run_index)
            cache_path.unlink()

    @staticmethod
    def save_test_results(
        experiment_name: str,
        results: Dict[str, Any]
    ) -> None:
        """Save test results summary.

        Args:
            experiment_name: Name of the experiment
            results: Summary of all test runs (mean, stddev, etc.)
        """
        results["timestamp"] = datetime.utcnow().isoformat()
        results_path = ExperimentCache._get_results_path(experiment_name)
        results_path.parent.mkdir(parents=True, exist_ok=True)
        with open(results_path, "w") as f:
            json.dump(results, f, indent=2)

    @staticmethod
    def get_test_results(experiment_name: str) -> Optional[Dict[str, Any]]:
        """Load test results summary.

        Returns:
            Cached test results or None if not found
        """
        results_path = ExperimentCache._get_results_path(experiment_name)
        if not results_path.exists():
            return None
        with open(results_path) as f:
            return json.load(f)


class PriceCache:
    """Cache for stock prices fetched from CALA API."""

    PRICES_DIR = CACHE_DIR / "prices"

    @classmethod
    def _path(cls, ticker: str, date: str) -> Path:
        """Get cache file path for a specific ticker and date."""
        return cls.PRICES_DIR / f"{ticker}_{date}.json"

    @classmethod
    def get(cls, ticker: str, date: str) -> Optional[Dict[str, Any]]:
        """Load a cached price record.

        Args:
            ticker: Stock ticker symbol
            date: Date in YYYY-MM-DD format

        Returns:
            Cached price record or None if not found
        """
        p = cls._path(ticker, date)
        if not p.exists():
            return None
        with open(p) as f:
            return json.load(f)

    @classmethod
    def save(cls, record: Dict[str, Any]) -> None:
        """Save a price record to cache.

        Args:
            record: Price record dict with 'ticker' and 'date' keys
        """
        p = cls._path(record["ticker"], record["date"])
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w") as f:
            json.dump(record, f, indent=2)

    @classmethod
    def exists(cls, ticker: str, date: str) -> bool:
        """Check if a price record is cached.

        Args:
            ticker: Stock ticker symbol
            date: Date in YYYY-MM-DD format

        Returns:
            True if cached, False otherwise
        """
        return cls._path(ticker, date).exists()
