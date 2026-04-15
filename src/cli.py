import click
import sys
from pathlib import Path
from importlib import import_module
from src.config import PROJECT_ROOT
from src.cache import ExperimentCache
from src.backtester import Backtester
from src.submission import PortfolioSubmitter
from src.portfolio import PortfolioValidator


def discover_experiments() -> dict:
    """Discover all available experiments by scanning src/experiments/."""
    experiments_dir = PROJECT_ROOT / "src" / "experiments"
    experiments = {}

    # Scan for all Python files (exclude base.py and __init__.py)
    for exp_file in experiments_dir.glob("*.py"):
        if exp_file.name in ("base.py", "__init__.py"):
            continue

        module_name = exp_file.stem
        try:
            module = import_module(f"src.experiments.{module_name}")
            # Look for Experiment subclasses in the module
            for attr_name in dir(module):
                attr = getattr(module, attr_name)
                if (
                    isinstance(attr, type) and
                    attr_name != "Experiment" and
                    hasattr(attr, "name") and
                    hasattr(attr, "run")
                ):
                    experiments[module_name] = attr
        except ImportError as e:
            print(f"Warning: Failed to load {module_name}: {e}", file=sys.stderr)

    return experiments


@click.group()
def cli():
    """CALA Hackathon Portfolio Manager CLI."""
    pass


@cli.command()
@click.argument("name")
def create(name):
    """Create a new experiment scaffold.

    Example: cala create my_strategy
    """
    # Check if file already exists
    exp_file = PROJECT_ROOT / "src" / "experiments" / f"{name}.py"
    if exp_file.exists():
        click.echo(f"Error: {exp_file} already exists", err=True)
        sys.exit(1)

    class_name = "".join(word.capitalize() for word in name.split("_"))

    template = f'''from src.experiments.base import Experiment, Portfolio
from src.data_sources.cala import CALADataSource
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS


class {class_name}(Experiment):
    """
    Auto-generated experiment: {name}

    Strategy:
    - TODO: Describe your research strategy here
    """

    name = "{name}"
    version = "0.1"

    def __init__(self):
        self.cala = CALADataSource()
        self.data_sources = [self.cala]

    def run(self) -> Portfolio:
        """Execute the strategy once."""
        # TODO: Implement your portfolio allocation logic
        # Example: research companies, score them, allocate budget

        # For now, return a dummy portfolio with equal weights
        num_stocks = MIN_STOCKS
        amount_per_stock = TOTAL_BUDGET / num_stocks

        allocations = {{}}
        for i in range(num_stocks):
            ticker = f"STOCK{{i:02d}}"  # Placeholder
            allocations[ticker] = amount_per_stock

        # Normalize to exact budget
        allocations = PortfolioValidator.normalize(allocations)

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={{"strategy": "{name}"}}
        )
'''

    content = template

    exp_file.write_text(content)
    click.echo(f"Created {exp_file}")
    click.echo(f"Edit the file to implement your strategy.")


@cli.command()
@click.argument("name")
@click.option("--runs", default=5, help="Number of test runs (default: 5)")
@click.option("--force", is_flag=True, help="Force re-run even if cached")
def test(name, runs, force):
    """Test an experiment by running it N times.

    Example: cala test my_strategy --runs 5
    """
    experiments = discover_experiments()

    # Try exact match or wildcard match
    matching = [k for k in experiments.keys() if name in k]
    if not matching:
        click.echo(f"Error: No experiment matching '{name}'", err=True)
        click.echo(f"Available: {', '.join(experiments.keys())}", err=True)
        sys.exit(1)

    if len(matching) > 1:
        click.echo(f"Error: Multiple experiments match '{name}': {matching}", err=True)
        sys.exit(1)

    exp_name = matching[0]
    exp_class = experiments[exp_name]
    exp_instance = exp_class()

    backtester = Backtester(exp_instance, num_runs=runs)
    results = backtester.run(force_rerun=force)

    click.echo(f"\nResults saved to results/{exp_name}_test_results.json")


@cli.command()
@click.argument("name")
@click.option("--agent", default="AlphaTrader", help="Agent name for submission")
@click.option("--version", default="1.0", help="Agent version")
@click.option("--run", default=0, help="Run index to submit (default: 0, the first)")
def submit(name, agent, version, run):
    """Submit an experiment's portfolio to the leaderboard.

    Example: cala submit my_strategy --agent AlphaTrader --run 0
    """
    experiments = discover_experiments()

    # Try exact match or wildcard match
    matching = [k for k in experiments.keys() if name in k]
    if not matching:
        click.echo(f"Error: No experiment matching '{name}'", err=True)
        sys.exit(1)

    if len(matching) > 1:
        click.echo(f"Error: Multiple experiments match '{name}': {matching}", err=True)
        sys.exit(1)

    exp_name = matching[0]

    # Load cached portfolio from the specified run
    cached = ExperimentCache.get_run(exp_name, run)
    if not cached:
        click.echo(f"Error: No cached run found for {exp_name} run {run}", err=True)
        click.echo(f"Run 'cala test {exp_name}' first", err=True)
        sys.exit(1)

    portfolio_data = cached["portfolio"]
    from src.experiments.base import Portfolio
    portfolio = Portfolio(
        allocations=portfolio_data["allocations"],
        total=portfolio_data["total"],
        num_stocks=portfolio_data["num_stocks"],
        metadata=portfolio_data.get("metadata", {})
    )

    # Validate before submitting
    is_valid, error = PortfolioValidator.validate(portfolio.allocations)
    if not is_valid:
        click.echo(f"Error: Portfolio is invalid: {error}", err=True)
        sys.exit(1)

    # Submit
    submitter = PortfolioSubmitter()
    result = submitter.submit(portfolio, agent_name=agent, agent_version=version)

    click.echo(f"Submission response: {result}")


@cli.command()
def list_experiments():
    """List all available experiments and cached results."""
    experiments = discover_experiments()

    if not experiments:
        click.echo("No experiments found.")
        return

    click.echo(f"\nFound {len(experiments)} experiment(s):\n")

    for exp_name, exp_class in sorted(experiments.items()):
        exp = exp_class()
        cached_runs = ExperimentCache.list_runs(exp_name)
        test_results = ExperimentCache.get_test_results(exp_name)

        click.echo(f"  {exp_name}")
        click.echo(f"    Version: {exp.version}")
        click.echo(f"    Cached runs: {cached_runs if cached_runs else 'none'}")

        if test_results:
            agg = test_results.get("aggregates", {})
            if agg:
                click.echo(f"    Mean portfolio value: ${agg.get('mean_total_invested', 0):,.2f}")
                click.echo(f"    Mean top-10 concentration: {agg.get('mean_top_10_concentration_pct', 0):.1f}%")

        click.echo()


if __name__ == "__main__":
    cli()
