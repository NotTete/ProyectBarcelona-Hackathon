"""Textual TUI for CALA Portfolio Manager."""

import threading
from datetime import datetime
from rich.table import Table
from textual.app import App, ComposeResult
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Header, Footer, Input, DataTable, Static, Label, Button, RichLog
from textual.screen import Screen, ModalScreen
from textual.binding import Binding

from src.cli import discover_experiments, create_experiment, get_experiment_instance
from src.cache import ExperimentCache
from src.backtester import Backtester
from src.submission import PortfolioSubmitter
from src.portfolio import PortfolioValidator
from src.trie import Trie


class ResultModal(ModalScreen):
    """Modal to display test/submit results."""

    def __init__(self, title: str, results: dict) -> None:
        super().__init__()
        self.title = title
        self.results = results

    def compose(self) -> ComposeResult:
        yield Header(self.title)
        yield Static(self._format_results())
        yield Footer()

    def _format_results(self) -> str:
        """Format results dict as readable text."""
        if "aggregates" in self.results:
            # Backtester results
            agg = self.results.get("aggregates", {})
            runs = self.results.get("num_runs", 0)
            lines = [
                f"[bold]Test Results[/]",
                f"Runs: {runs}",
                f"Mean Value: ${agg.get('mean_total_invested', 0):,.0f}",
                f"Stdev Value: ${agg.get('stdev_total_invested', 0):,.0f}",
                f"Stocks: {agg.get('mean_num_stocks', 0):.0f}",
                f"Top-10 Concentration: {agg.get('mean_top_10_concentration_pct', 0):.1f}%",
            ]
        else:
            # Submit results
            lines = [
                f"[bold]Submission Result[/]",
                str(self.results),
            ]
        return "\n".join(lines)

    def on_key(self, event) -> None:
        """Close modal on any key press."""
        if event.key in ("escape", "enter", " ", "q"):
            self.app.pop_screen()


class MainScreen(Screen):
    """Main screen showing experiments list with search."""

    BINDINGS = [
        Binding("t", "test", "Test", show=True),
        Binding("s", "submit", "Submit", show=True),
        Binding("c", "create", "Create", show=True),
        Binding("r", "refresh", "Refresh", show=True),
        Binding("/", "search_focus", "Search", show=False),
        Binding("q", "quit", "Quit", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Header()
        yield Input(
            placeholder="filter experiments...",
            id="search-input",
        )
        yield DataTable(id="experiments-table")
        yield Footer()

    def on_mount(self) -> None:
        """Populate experiments table on mount."""
        self.load_experiments()

    def load_experiments(self) -> None:
        """Load and display experiments in table."""
        try:
            experiments = discover_experiments()
        except RuntimeError as e:
            self.app.notify(str(e), severity="error")
            return

        table = self.query_one("#experiments-table", DataTable)
        table.clear()

        # Add columns
        table.add_columns("Experiment", "Version", "Runs", "Mean Value")

        # Build trie for search
        self.trie = Trie()
        self.experiments = experiments

        for exp_name in sorted(experiments.keys()):
            self.trie.insert(exp_name)
            exp_class = experiments[exp_name]
            exp = exp_class()

            test_results = ExperimentCache.get_test_results(exp_name)
            cached_runs = ExperimentCache.list_runs(exp_name)

            runs_str = f"{len(cached_runs)} run(s)" if cached_runs else "no runs"

            value_str = ""
            if test_results:
                agg = test_results.get("aggregates", {})
                mean_val = agg.get("mean_total_invested", 0)
                if mean_val:
                    value_str = f"${mean_val:,.0f}"

            table.add_row(exp_name, exp.version, runs_str, value_str)

    def on_input_changed(self, event: Input.Changed) -> None:
        """Filter table as user types in search input."""
        if event.input.id != "search-input":
            return

        prefix = event.value.strip()
        if not prefix:
            # Show all experiments
            self.load_experiments()
            return

        # Filter via trie
        matches = self.trie.search_prefix(prefix)
        table = self.query_one("#experiments-table", DataTable)
        table.clear()
        table.add_columns("Experiment", "Version", "Runs", "Mean Value")

        for exp_name in matches:
            exp_class = self.experiments[exp_name]
            exp = exp_class()

            test_results = ExperimentCache.get_test_results(exp_name)
            cached_runs = ExperimentCache.list_runs(exp_name)

            runs_str = f"{len(cached_runs)} run(s)" if cached_runs else "no runs"
            value_str = ""
            if test_results:
                agg = test_results.get("aggregates", {})
                mean_val = agg.get("mean_total_invested", 0)
                if mean_val:
                    value_str = f"${mean_val:,.0f}"

            table.add_row(exp_name, exp.version, runs_str, value_str)

    def _get_selected_experiment(self) -> str | None:
        """Get experiment name from selected row."""
        table = self.query_one("#experiments-table", DataTable)
        if not table.row_count:
            return None
        try:
            row_idx = table.cursor_row
            if row_idx is None:
                return None
            exp_name = table.get_cell(row_idx, 0)
            return exp_name
        except Exception:
            return None

    def action_test(self) -> None:
        """Open test screen for selected experiment."""
        exp_name = self._get_selected_experiment()
        if not exp_name:
            self.app.notify("No experiment selected", severity="warning")
            return
        self.app.push_screen(RunScreen(exp_name))

    def action_submit(self) -> None:
        """Open submit screen for selected experiment."""
        exp_name = self._get_selected_experiment()
        if not exp_name:
            self.app.notify("No experiment selected", severity="warning")
            return
        self.app.push_screen(SubmitScreen(exp_name))

    def action_create(self) -> None:
        """Open create screen."""
        self.app.push_screen(CreateScreen())

    def action_refresh(self) -> None:
        """Refresh experiments list."""
        self.load_experiments()

    def action_search_focus(self) -> None:
        """Focus search input."""
        self.query_one("#search-input", Input).focus()

    def action_quit(self) -> None:
        """Quit application."""
        self.app.exit()


class RunScreen(Screen):
    """Screen for running experiment tests."""

    BINDINGS = [
        Binding("escape", "back", "Back", show=True),
    ]

    def __init__(self, exp_name: str) -> None:
        super().__init__()
        self.exp_name = exp_name
        self.results = None

    def compose(self) -> ComposeResult:
        yield Header(f"Testing {self.exp_name}")
        yield RichLog(id="test-log", markup=True)
        yield Footer()

    def on_mount(self) -> None:
        """Start experiment test."""
        log = self.query_one("#test-log", RichLog)
        log.write(f"Starting test of {self.exp_name}...\n")

        def run_test():
            try:
                experiments = discover_experiments()
                exp_name, exp_instance = get_experiment_instance(self.exp_name, experiments)

                def on_run_complete(run_idx: int, cached: bool) -> None:
                    source = "cache" if cached else "fresh"
                    self.app.call_from_thread(
                        lambda: log.write(f"Run {run_idx}: {source}\n")
                    )

                bt = Backtester(exp_instance, num_runs=5)
                results = bt.run(force_rerun=False, on_run_complete=on_run_complete)
                self.results = results

                log.write("[green]✓ Test complete![/]\n")
                self.app.call_from_thread(self._show_results)

            except Exception as e:
                log.write(f"[red]Error: {e}[/]\n")
                self.app.call_from_thread(
                    lambda: self.app.notify(str(e), severity="error")
                )

        thread = threading.Thread(target=run_test, daemon=True)
        thread.start()

    def _show_results(self) -> None:
        """Display results in modal."""
        if self.results:
            self.app.push_screen(ResultModal("Test Results", self.results))

    def action_back(self) -> None:
        """Return to main screen."""
        self.app.pop_screen()


class CreateScreen(Screen):
    """Screen for creating new experiment."""

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("enter", "create", "Create", show=True),
    ]

    def compose(self) -> ComposeResult:
        yield Header("Create New Experiment")
        yield Container(
            Label("Experiment name (snake_case):"),
            Input(placeholder="my_strategy", id="exp-name"),
            id="create-container",
        )
        yield Footer()

    def on_mount(self) -> None:
        """Focus name input."""
        self.query_one("#exp-name", Input).focus()

    def action_create(self) -> None:
        """Create experiment from input."""
        name = self.query_one("#exp-name", Input).value.strip()
        if not name:
            self.app.notify("Experiment name required", severity="warning")
            return

        try:
            create_experiment(name)
            self.app.notify(f"Created experiment '{name}'", severity="information")
            self.app.pop_screen()
            # Refresh main screen
            main = self.app.screen
            if isinstance(main, MainScreen):
                main.load_experiments()
        except FileExistsError as e:
            self.app.notify(str(e), severity="error")
        except Exception as e:
            self.app.notify(f"Error: {e}", severity="error")

    def action_cancel(self) -> None:
        """Close without creating."""
        self.app.pop_screen()


class SubmitScreen(Screen):
    """Screen for submitting experiment to leaderboard."""

    BINDINGS = [
        Binding("escape", "cancel", "Cancel", show=True),
        Binding("enter", "submit", "Submit", show=True),
    ]

    def __init__(self, exp_name: str) -> None:
        super().__init__()
        self.initial_exp_name = exp_name
        self.selected_exp_name = exp_name

    def compose(self) -> ComposeResult:
        yield Header("Submit to Leaderboard")
        yield Container(
            Label("Experiment:"),
            Input(
                placeholder="filter experiments...",
                id="exp-search",
                value=self.initial_exp_name,
            ),
            DataTable(id="submit-exp-table"),
            Label("Agent name:"),
            Input(
                placeholder="AlphaTrader",
                id="agent-name",
                value="AlphaTrader",
            ),
            Label("Version:"),
            Input(
                placeholder="1.0",
                id="agent-version",
                value="1.0",
            ),
            Label("Run index:"),
            Input(
                placeholder="0",
                id="run-index",
                value="0",
            ),
            id="submit-container",
        )
        yield Footer()

    def on_mount(self) -> None:
        """Populate experiment table and search."""
        self._populate_exp_table()
        self.query_one("#exp-search", Input).focus()

    def _populate_exp_table(self, prefix: str = "") -> None:
        """Populate experiment table with optional prefix filter."""
        try:
            experiments = discover_experiments()
        except RuntimeError as e:
            self.app.notify(str(e), severity="error")
            return

        # Build trie
        trie = Trie()
        for exp_name in experiments.keys():
            trie.insert(exp_name)

        # Filter by prefix
        if prefix:
            matches = trie.search_prefix(prefix)
        else:
            matches = sorted(experiments.keys())

        table = self.query_one("#submit-exp-table", DataTable)
        table.clear()
        table.add_columns("Experiment")

        for exp_name in matches:
            table.add_row(exp_name)

        self.cached_experiments = experiments

    def on_input_changed(self, event: Input.Changed) -> None:
        """Filter experiment table as user types."""
        if event.input.id != "exp-search":
            return
        prefix = event.value.strip()
        self._populate_exp_table(prefix)

    def _get_selected_experiment(self) -> str | None:
        """Get selected experiment from table."""
        table = self.query_one("#submit-exp-table", DataTable)
        if not table.row_count:
            return None
        try:
            row_idx = table.cursor_row
            if row_idx is None:
                return None
            return table.get_cell(row_idx, 0)
        except Exception:
            return None

    def action_submit(self) -> None:
        """Submit selected experiment."""
        exp_name = self._get_selected_experiment()
        if not exp_name:
            self.app.notify("No experiment selected", severity="warning")
            return

        agent_name = self.query_one("#agent-name", Input).value.strip()
        agent_version = self.query_one("#agent-version", Input).value.strip()
        run_idx_str = self.query_one("#run-index", Input).value.strip()

        if not agent_name:
            self.app.notify("Agent name required", severity="warning")
            return

        try:
            run_idx = int(run_idx_str) if run_idx_str else 0
        except ValueError:
            self.app.notify("Run index must be a number", severity="error")
            return

        def submit_in_thread():
            try:
                cached = ExperimentCache.get_run(exp_name, run_idx)
                if not cached:
                    self.app.call_from_thread(
                        lambda: self.app.notify(
                            f"No cached run for {exp_name} run {run_idx}",
                            severity="error",
                        )
                    )
                    return

                portfolio_data = cached["portfolio"]
                from src.experiments.base import Portfolio
                portfolio = Portfolio(
                    allocations=portfolio_data["allocations"],
                    total=portfolio_data["total"],
                    num_stocks=portfolio_data["num_stocks"],
                    metadata=portfolio_data.get("metadata", {}),
                )

                is_valid, error = PortfolioValidator.validate(portfolio.allocations)
                if not is_valid:
                    self.app.call_from_thread(
                        lambda: self.app.notify(f"Invalid portfolio: {error}", severity="error")
                    )
                    return

                submitter = PortfolioSubmitter()
                result = submitter.submit(portfolio, agent_name=agent_name, agent_version=agent_version)

                self.app.call_from_thread(
                    lambda: self.app.push_screen(ResultModal("Submission Result", result))
                )
                self.app.call_from_thread(lambda: self.app.pop_screen())

            except Exception as e:
                self.app.call_from_thread(
                    lambda: self.app.notify(f"Error: {e}", severity="error")
                )

        thread = threading.Thread(target=submit_in_thread, daemon=True)
        thread.start()

    def action_cancel(self) -> None:
        """Close without submitting."""
        self.app.pop_screen()


class PortfolioApp(App):
    """Main CALA Portfolio Manager TUI application."""

    TITLE = "CALA Portfolio Manager"
    BINDINGS = [
        Binding("q", "quit", "Quit"),
    ]

    CSS = """
    Screen {
        background: $surface;
        color: $text;
    }

    DataTable {
        height: 1fr;
        border: solid $primary;
    }

    Input {
        margin: 1 0;
    }

    Label {
        margin-top: 1;
        text-style: bold;
    }

    #search-input {
        dock: top;
        height: 3;
    }

    #experiments-table {
        dock: top;
        height: 1fr;
    }

    #create-container {
        width: 80;
        height: auto;
        border: solid $accent;
        padding: 1;
    }

    #submit-container {
        width: 80;
        height: auto;
        border: solid $accent;
        padding: 1;
    }

    #submit-exp-table {
        height: 5;
        border: solid $secondary;
        margin: 1 0;
    }
    """

    def on_mount(self) -> None:
        """Show main screen on app start."""
        self.push_screen(MainScreen())

    def action_quit(self) -> None:
        """Quit application."""
        self.exit()
