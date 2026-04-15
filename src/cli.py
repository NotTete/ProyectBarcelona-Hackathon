"""Click CLI for CALA Portfolio Manager with fuzzy finding + interactive menus."""

import click
import sys
import difflib
from pathlib import Path
from importlib import import_module

from src.config import PROJECT_ROOT
from src.cache import ExperimentCache
from src.backtester import Backtester
from src.submission import PortfolioSubmitter, SubmissionError
from src.portfolio import PortfolioValidator
from src.ui import tui


def discover_experiments() -> dict:
    """Discover all available experiments by scanning src/experiments/."""
    experiments_dir = PROJECT_ROOT / "src" / "experiments"
    experiments = {}

    for exp_file in experiments_dir.glob("*.py"):
        if exp_file.name in ("base.py", "__init__.py"):
            continue

        module_name = exp_file.stem
        try:
            module = import_module(f"src.experiments.{module_name}")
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
            tui.console.print(f"[dim]Warning: Failed to load {module_name}: {e}[/]", err=True)

    return experiments


def _experiment_names() -> list[str]:
    return sorted(discover_experiments().keys())


def _experiment_completer(ctx, param, incomplete):
    """Click shell completion callback for experiment names."""
    return [
        click.shell_completion.CompletionItem(name)
        for name in _experiment_names()
        if name.startswith(incomplete)
    ]


def _fuzzy_match(name: str, candidates: list[str]) -> tuple[str | None, list[str]]:
    """Return (exact_or_unique_match, close_matches)."""
    substr = [c for c in candidates if name in c]
    if len(substr) == 1:
        return substr[0], []
    if len(substr) > 1:
        return None, substr

    close = difflib.get_close_matches(name, candidates, n=5, cutoff=0.4)
    return None, close


def _resolve_experiment(name: str | None, experiments: dict, command: str) -> tuple[str, type]:
    """Resolve experiment name with fuzzy matching + interactive numbered picker."""
    names = list(experiments.keys())

    if not name:
        # Show numbered list
        tui.print_header(f"Select {command.capitalize()} Experiment")
        sorted_names = sorted(names)
        for idx, exp_name in enumerate(sorted_names, 1):
            exp_class = experiments[exp_name]
            exp = exp_class()
            cached_runs = ExperimentCache.list_runs(exp_name)
            runs_info = f"({len(cached_runs)} runs)" if cached_runs else "(no runs)"
            tui.console.print(f"  {idx:2d}. {exp_name:<40} v{exp.version} {runs_info}")

        idx = click.prompt("Select by number", type=click.IntRange(1, len(sorted_names)))
        name = sorted_names[idx - 1]
        return name, experiments[name]

    if name in experiments:
        return name, experiments[name]

    match, candidates = _fuzzy_match(name, names)
    if match:
        tui.print_success(f"Matched [cyan]'{name}'[/] → [bold cyan]{match}[/]")
        return match, experiments[match]

    if candidates:
        tui.print_error(f"No exact match for '{name}'.", title="No Match")
        tui.print_suggestions(candidates)
        tui.console.print(f"[dim]Run:[/]  uv run python main.py {command} <name>")
    else:
        tui.print_error(f"No experiment matching '{name}'.", title="Not Found")
        tui.print_experiment_table(experiments, "Available Experiments")

    sys.exit(1)


def _resolve_run(exp_name: str) -> int:
    """Resolve run index. If multiple cached runs, show interactive menu."""
    cached_runs = ExperimentCache.list_runs(exp_name)

    if not cached_runs:
        tui.print_error(
            f"No cached runs for {exp_name}. Run: uv run python main.py test {exp_name}",
            title="No Cache",
        )
        sys.exit(1)

    if len(cached_runs) == 1:
        return cached_runs[0]

    # Multiple runs: interactive menu
    tui.print_header(f"Select Run for {exp_name}")
    table = click.style("Run | Source", fg="cyan", bold=True)
    tui.console.print(table)

    for run_idx in sorted(cached_runs):
        tui.console.print(f" {run_idx}  | cached")

    run_idx = click.prompt(
        "Run index",
        type=click.IntRange(min=min(cached_runs), max=max(cached_runs)),
        default=cached_runs[-1],
    )
    return run_idx


@click.group()
def cli():
    """CALA Hackathon Portfolio Manager CLI.

    \b
    Quick start:
      list-experiments       Show all experiments + results
      create <name>          Scaffold new experiment
      test <name>            Run experiment N times
      submit <name>          Submit to leaderboard
      completions            Shell autocompletion setup

    Tip: omit <name> for interactive picker with fuzzy search.
    """
    pass


@cli.command()
@click.argument("name", default="", shell_complete=_experiment_completer)
def create(name):
    """Scaffold a new experiment.

    Omit NAME for interactive prompt.
    """
    if not name:
        name = click.prompt("Experiment name")

    exp_file = PROJECT_ROOT / "src" / "experiments" / f"{name}.py"
    if exp_file.exists():
        tui.print_error(f"{exp_file} already exists")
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

        num_stocks = MIN_STOCKS
        amount_per_stock = TOTAL_BUDGET / num_stocks

        allocations = {{}}
        for i in range(num_stocks):
            ticker = f"STOCK{{i:02d}}"  # Placeholder
            allocations[ticker] = amount_per_stock

        allocations = PortfolioValidator.normalize(allocations)

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={{"strategy": "{name}"}}
        )
'''

    exp_file.write_text(template)
    tui.print_success(f"Created [cyan]{exp_file}[/]")
    tui.console.print(f"[dim]Next:[/]  edit the file, then run:  uv run python main.py test {name}")


@cli.command()
@click.argument("name", default="", shell_complete=_experiment_completer)
@click.option("--runs", default=5, show_default=True, help="Number of test runs")
@click.option("--force", is_flag=True, help="Force re-run even if cached")
def test(name, runs, force):
    """Test an experiment by running it N times.

    Omit NAME for interactive picker with fuzzy search.

    \b
    Examples:
      uv run python main.py test
      uv run python main.py test demo
      uv run python main.py test experiment_001 --runs 10 --force
    """
    experiments = discover_experiments()
    if not experiments:
        tui.print_warning("No experiments found. Run: uv run python main.py create <name>")
        sys.exit(1)

    exp_name, exp_class = _resolve_experiment(name or None, experiments, "test")
    exp_instance = exp_class()

    tui.print_header(f"Testing  {exp_name}  ({runs} run(s))")

    with tui.run_progress(runs, exp_name) as (progress, task):
        def on_run_complete(run_idx: int, cached: bool) -> None:
            progress.advance(task)

        backtester = Backtester(exp_instance, num_runs=runs)
        results = backtester.run(force_rerun=force, on_run_complete=on_run_complete)

    tui.print_test_results(results)
    tui.print_success(f"Results saved to [dim]results/{exp_name}_test_results.json[/]")


@cli.command()
@click.argument("name", default="", shell_complete=_experiment_completer)
@click.option("--agent", default="AlphaTrader", show_default=True, help="Agent name")
@click.option("--version", default="1.0", show_default=True, help="Agent version")
@click.option("--run", default=None, type=int, help="Run index to submit (interactive if omitted)")
def submit(name, agent, version, run):
    """Submit an experiment's portfolio to the leaderboard.

    Omit NAME for interactive picker. If --run not specified, shows menu.

    \b
    Examples:
      uv run python main.py submit
      uv run python main.py submit experiment_001 --agent MyBot --run 0
      uv run python main.py submit demo --run 1
    """
    experiments = discover_experiments()
    exp_name, _ = _resolve_experiment(name or None, experiments, "submit")

    # Resolve run interactively if not specified
    if run is None:
        run = _resolve_run(exp_name)

    cached = ExperimentCache.get_run(exp_name, run)
    if not cached:
        tui.print_error(
            f"No cached run for [bold]{exp_name}[/] run {run}.\n"
            f"Run first:  uv run python main.py test {exp_name}",
            title="Missing Cache",
        )
        sys.exit(1)

    portfolio_data = cached["portfolio"]
    from src.experiments.base import Portfolio
    portfolio = Portfolio(
        allocations=portfolio_data["allocations"],
        total=portfolio_data["total"],
        num_stocks=portfolio_data["num_stocks"],
        metadata=portfolio_data.get("metadata", {})
    )

    is_valid, error = PortfolioValidator.validate(portfolio.allocations)
    if not is_valid:
        tui.print_error(f"Portfolio invalid: {error}")
        sys.exit(1)

    tui.print_info(f"Submitting {exp_name} (run {run}) as agent [bold]{agent}[/] v{version}...")
    submitter = PortfolioSubmitter()
    try:
        result = submitter.submit(portfolio, agent_name=agent, agent_version=version)
        tui.console.print_json(data=result)
    except SubmissionError as e:
        tui.print_error(str(e), title="Submission Failed")
        sys.exit(1)


@cli.command("list-experiments")
def list_experiments():
    """List all available experiments and cached results."""
    tui.print_header("CALA Portfolio Manager")
    experiments = discover_experiments()
    if not experiments:
        tui.console.print("[dim]No experiments found.[/]")
        return
    tui.print_experiment_table(experiments)


@cli.command()
def completions():
    """Print shell autocompletion setup instructions.

    \b
    Supports bash, zsh, and fish.
    After setup, TAB-complete experiment names in test/submit/create commands.
    """
    tui.print_header("Shell Autocompletion Setup")
    tui.console.print("""
[bold]Bash[/] [dim](~/.bashrc)[/]:
  eval "$(_MAIN_COMPLETE=bash_source uv run python main.py)"

[bold]Zsh[/] [dim](~/.zshrc)[/]:
  eval "$(_MAIN_COMPLETE=zsh_source uv run python main.py)"

[bold]Fish[/] [dim](~/.config/fish/config.fish)[/]:
  _MAIN_COMPLETE=fish_source uv run python main.py | source

After adding, restart your shell or source the config file.
Tab-complete experiment names in: [cyan]test[/], [cyan]submit[/], [cyan]create[/]
""")


if __name__ == "__main__":
    cli()
