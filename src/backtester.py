import statistics
from typing import Any, Callable, Dict, Optional
from src.experiments.base import Experiment, Portfolio
from src.cache import ExperimentCache
from src.portfolio import PortfolioValidator


class Backtester:
    """Run experiments multiple times, compute aggregate metrics."""

    def __init__(self, experiment: Experiment, num_runs: int = 5):
        self.experiment = experiment
        self.num_runs = num_runs

    def _compute_metrics(self, portfolio: Portfolio) -> Dict[str, Any]:
        """Compute descriptive metrics for a portfolio."""
        allocations = portfolio.allocations
        total = portfolio.total
        num_stocks = portfolio.num_stocks

        sorted_allocs = sorted(allocations.items(), key=lambda x: x[1], reverse=True)
        top_10_amount = sum(v for _, v in sorted_allocs[:10])
        top_10_pct = (top_10_amount / total * 100) if total > 0 else 0

        allocation_values = list(allocations.values())
        mean_alloc = statistics.mean(allocation_values) if allocation_values else 0
        stdev_alloc = statistics.stdev(allocation_values) if len(allocation_values) > 1 else 0

        return {
            "num_stocks": num_stocks,
            "total_invested": total,
            "mean_per_stock": mean_alloc,
            "stdev_per_stock": stdev_alloc,
            "top_10_concentration_pct": top_10_pct,
            "largest_position": sorted_allocs[0][1] if sorted_allocs else 0,
            "largest_position_ticker": sorted_allocs[0][0] if sorted_allocs else None,
        }

    def run(
        self,
        force_rerun: bool = False,
        on_run_complete: Optional[Callable[[int, bool], None]] = None,
    ) -> Dict[str, Any]:
        """Run experiment N times and compute aggregate metrics.

        Args:
            force_rerun: If True, ignore cache and re-run all experiments
            on_run_complete: Optional callback(run_idx, cached) called after each run

        Returns:
            Dictionary with aggregate results and all run data
        """
        all_metrics = []
        all_portfolios = []
        run_data = []

        # Determine which runs to actually execute
        cached_runs = [] if force_rerun else ExperimentCache.list_runs(self.experiment.name)
        runs_to_execute = list(range(self.num_runs))

        print(f"Running {self.experiment.name} v{self.experiment.version}...")
        print(f"  Cached runs: {cached_runs}")
        print(f"  Runs to execute: {[r for r in runs_to_execute if r not in cached_runs]}")

        for run_idx in range(self.num_runs):
            # Try to load from cache first
            if run_idx in cached_runs and not force_rerun:
                cached = ExperimentCache.get_run(self.experiment.name, run_idx)
                if cached:
                    print(f"  Run {run_idx + 1}/{self.num_runs}: loaded from cache")
                    portfolio = Portfolio(
                        allocations=cached["portfolio"]["allocations"],
                        total=cached["portfolio"]["total"],
                        num_stocks=cached["portfolio"]["num_stocks"],
                        metadata=cached["portfolio"].get("metadata", {})
                    )
                    metrics = cached["metrics"]
                    all_portfolios.append(portfolio)
                    all_metrics.append(metrics)
                    run_data.append({
                        "run_index": run_idx,
                        "cached": True,
                        "metrics": metrics
                    })
                    if on_run_complete:
                        on_run_complete(run_idx, True)
                    continue

            # Execute the experiment
            print(f"  Run {run_idx + 1}/{self.num_runs}: executing...")
            portfolio = self.experiment.run()

            # Validate
            is_valid, error = PortfolioValidator.validate(portfolio.allocations)
            if not is_valid:
                raise ValueError(f"Run {run_idx} produced invalid portfolio: {error}")

            metrics = self._compute_metrics(portfolio)

            # Cache the run
            ExperimentCache.save_run(
                self.experiment.name,
                run_idx,
                portfolio,
                metrics
            )

            all_portfolios.append(portfolio)
            all_metrics.append(metrics)
            run_data.append({
                "run_index": run_idx,
                "cached": False,
                "metrics": metrics
            })
            if on_run_complete:
                on_run_complete(run_idx, False)

        # Aggregate results
        if all_metrics:
            metric_keys = list(all_metrics[0].keys())
            aggregates = {}

            for key in metric_keys:
                values = [m[key] for m in all_metrics if isinstance(m.get(key), (int, float))]
                if values:
                    aggregates[f"mean_{key}"] = statistics.mean(values)
                    aggregates[f"stdev_{key}"] = (
                        statistics.stdev(values) if len(values) > 1 else 0
                    )

            results = {
                "experiment": self.experiment.name,
                "version": self.experiment.version,
                "num_runs": self.num_runs,
                "aggregates": aggregates,
                "runs": run_data,
            }

            # Save test results
            ExperimentCache.save_test_results(self.experiment.name, results)

            # Print summary
            print(f"\nTest Results for {self.experiment.name}:")
            print(f"  Runs completed: {self.num_runs}")
            for key, value in sorted(aggregates.items()):
                if not key.startswith("stdev"):
                    print(f"  {key}: {value:.2f}" if isinstance(value, float) else f"  {key}: {value}")

            return results
        else:
            raise RuntimeError("No experiment runs completed")
