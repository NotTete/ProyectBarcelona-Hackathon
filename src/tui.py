"""Rich TUI helpers for the CALA Portfolio Manager CLI."""

from contextlib import contextmanager
from typing import Generator

from rich.console import Console
from rich.panel import Panel
from rich.progress import (
    BarColumn,
    MofNCompleteColumn,
    Progress,
    SpinnerColumn,
    TaskID,
    TextColumn,
    TimeElapsedColumn,
)
from rich.rule import Rule
from rich.table import Table
from rich import box

console = Console()


def print_header(title: str) -> None:
    """Print a section divider with colored title."""
    console.print(Rule(f"[bold magenta]{title}[/]", style="dim"))


def print_experiment_table(experiments: dict, title: str = "Available Experiments") -> None:
    """Print experiments as a rich Table."""
    from src.cache import ExperimentCache

    if not experiments:
        console.print("[dim]No experiments found.[/]")
        return

    table = Table(
        title=f"[bold]{title}[/] [dim]({len(experiments)})[/]",
        box=box.ROUNDED,
        header_style="bold white",
        show_lines=False,
        expand=False,
    )
    table.add_column("Experiment", style="cyan", min_width=40)
    table.add_column("Version", style="dim", justify="center")
    table.add_column("Runs", justify="center", min_width=10)
    table.add_column("Mean Value", justify="right", min_width=14)

    for exp_name in sorted(experiments.keys()):
        exp_class = experiments[exp_name]
        exp = exp_class()
        test_results = ExperimentCache.get_test_results(exp_name)
        cached_runs = ExperimentCache.list_runs(exp_name)

        if cached_runs:
            runs_str = f"[yellow]{len(cached_runs)} run(s)[/]"
        else:
            runs_str = "[dim]no runs[/]"

        value_str = ""
        if test_results:
            agg = test_results.get("aggregates", {})
            mean_val = agg.get("mean_total_invested", 0)
            if mean_val:
                value_str = f"[green]${mean_val:,.0f}[/]"

        table.add_row(exp_name, exp.version, runs_str, value_str)

    console.print()
    console.print(table)
    console.print()


def print_error(msg: str, title: str = "Error") -> None:
    """Print a red-bordered error panel."""
    console.print(Panel(f"[bold]{msg}[/]", title=f"[bold red]{title}[/]", border_style="red"))


def print_warning(msg: str, title: str = "Warning") -> None:
    """Print a yellow-bordered warning panel."""
    console.print(Panel(msg, title=f"[bold yellow]{title}[/]", border_style="yellow"))


def print_success(msg: str) -> None:
    """Print a green success message."""
    console.print(f"[bold green]✓[/] {msg}")


def print_info(msg: str) -> None:
    """Print a dim info message."""
    console.print(f"[dim]{msg}[/]")


def print_suggestions(candidates: list[str]) -> None:
    """Print fuzzy-match suggestions in yellow."""
    console.print("[bold yellow]Did you mean?[/]")
    for c in candidates:
        console.print(f"  [yellow]→[/] {c}")
    console.print()


def print_test_results(results: dict) -> None:
    """Print backtester results as a rich table + summary panel."""
    exp_name = results.get("experiment", "?")
    num_runs = results.get("num_runs", 0)
    agg = results.get("aggregates", {})
    runs = results.get("runs", [])

    # Per-run table
    run_table = Table(
        title=f"[bold]Run Details[/] — [cyan]{exp_name}[/]",
        box=box.SIMPLE_HEAVY,
        header_style="bold white",
    )
    run_table.add_column("Run", justify="center", style="dim")
    run_table.add_column("Source", justify="center")
    run_table.add_column("Stocks", justify="right")
    run_table.add_column("Total", justify="right")
    run_table.add_column("Top-10 %", justify="right")
    run_table.add_column("Largest", justify="right")

    for r in runs:
        m = r.get("metrics", {})
        source = "[dim]cache[/]" if r.get("cached") else "[yellow]fresh[/]"
        run_table.add_row(
            str(r["run_index"]),
            source,
            str(m.get("num_stocks", "-")),
            f"${m.get('total_invested', 0):,.0f}",
            f"{m.get('top_10_concentration_pct', 0):.1f}%",
            f"${m.get('largest_position', 0):,.0f}",
        )

    console.print()
    console.print(run_table)

    # Aggregate summary panel
    mean_val = agg.get("mean_total_invested", 0)
    mean_stocks = agg.get("mean_num_stocks", 0)
    mean_top10 = agg.get("mean_top_10_concentration_pct", 0)
    stdev_val = agg.get("stdev_total_invested", 0)
    mean_largest = agg.get("mean_largest_position", 0)

    summary = (
        f"[bold]Runs:[/] {num_runs}   "
        f"[bold]Mean value:[/] [green]${mean_val:,.0f}[/] [dim](±${stdev_val:,.0f})[/]   "
        f"[bold]Stocks:[/] {mean_stocks:.0f}   "
        f"[bold]Top-10:[/] {mean_top10:.1f}%   "
        f"[bold]Largest:[/] ${mean_largest:,.0f}"
    )
    console.print(Panel(summary, title="[bold]Summary[/]", border_style="green"))


@contextmanager
def run_progress(total: int, label: str) -> Generator[tuple[Progress, TaskID], None, None]:
    """Context manager: shows a progress bar for N experiment runs."""
    progress = Progress(
        SpinnerColumn(),
        TextColumn("[bold cyan]{task.description}[/]"),
        BarColumn(bar_width=30),
        MofNCompleteColumn(),
        TextColumn("[dim]runs[/]"),
        TimeElapsedColumn(),
        console=console,
        transient=False,
    )
    with progress:
        task = progress.add_task(label, total=total)
        yield progress, task
