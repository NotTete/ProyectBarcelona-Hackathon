"""CLI tests using click.testing.CliRunner + mocked dependencies."""

import pytest
from unittest.mock import ANY, MagicMock, patch
from click.testing import CliRunner
from src.cli import cli


def invoke(args: list[str], input: str | None = None):
    """Invoke CLI with given args; return CliRunner result."""
    runner = CliRunner()
    return runner.invoke(cli, args, input=input, catch_exceptions=False)


def _patch_cache():
    """Patch ExperimentCache at its source module to prevent file I/O."""
    return (
        patch("src.cache.ExperimentCache.get_test_results", return_value=None),
        patch("src.cache.ExperimentCache.list_runs", return_value=[]),
    )


# ============================================================================
# list-experiments
# ============================================================================

class TestListExperiments:
    def test_empty(self):
        with patch("src.cli.discover_experiments", return_value={}):
            result = invoke(["list-experiments"])
        assert result.exit_code == 0
        assert "No experiments found" in result.output

    def test_shows_experiment_name(self, fake_experiments):
        get_tr, list_runs = _patch_cache()
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            get_tr, list_runs,
        ):
            result = invoke(["list-experiments"])
        assert result.exit_code == 0
        assert "fake_exp" in result.output

    def test_shows_version(self, fake_experiments):
        get_tr, list_runs = _patch_cache()
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            get_tr, list_runs,
        ):
            result = invoke(["list-experiments"])
        assert "1.0" in result.output

    def test_shows_run_count(self, fake_experiments, backtester_results):
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cache.ExperimentCache.get_test_results", return_value=backtester_results),
            patch("src.cache.ExperimentCache.list_runs", return_value=[0, 1]),
        ):
            result = invoke(["list-experiments"])
        assert "2 run" in result.output


# ============================================================================
# test command
# ============================================================================

class TestTestCommand:
    def test_exact_match_runs_backtester(self, fake_experiments, backtester_results):
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cli.Backtester") as MockBT,
        ):
            MockBT.return_value.run.return_value = backtester_results
            result = invoke(["test", "fake_exp"])
        assert result.exit_code == 0
        MockBT.return_value.run.assert_called_once()

    def test_fuzzy_substring_match(self, fake_experiments, backtester_results):
        """Partial name 'fake' should resolve to 'fake_exp'."""
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cli.Backtester") as MockBT,
        ):
            MockBT.return_value.run.return_value = backtester_results
            result = invoke(["test", "fake"])
        assert result.exit_code == 0
        assert "fake_exp" in result.output

    def test_no_match_shows_error(self, fake_experiments):
        get_tr, list_runs = _patch_cache()
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            get_tr, list_runs,
        ):
            result = invoke(["test", "xyz_no_such_thing"])
        assert result.exit_code != 0
        assert "xyz_no_such_thing" in result.output or "Not Found" in result.output

    def test_fuzzy_close_match_suggestions(self, fake_experiments):
        """Typo 'faek_exp' should show suggestions for 'fake_exp'."""
        get_tr, list_runs = _patch_cache()
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            get_tr, list_runs,
        ):
            result = invoke(["test", "faek_exp"])
        assert result.exit_code != 0
        assert "fake_exp" in result.output

    def test_force_flag_passed_to_backtester(self, fake_experiments, backtester_results):
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cli.Backtester") as MockBT,
        ):
            MockBT.return_value.run.return_value = backtester_results
            invoke(["test", "fake_exp", "--force"])
        MockBT.return_value.run.assert_called_once_with(
            force_rerun=True, on_run_complete=ANY
        )

    def test_runs_option_sets_num_runs(self, fake_experiments, backtester_results):
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cli.Backtester") as MockBT,
        ):
            MockBT.return_value.run.return_value = backtester_results
            invoke(["test", "fake_exp", "--runs", "3"])
        _, kwargs = MockBT.call_args
        assert kwargs.get("num_runs") == 3


# ============================================================================
# create command
# ============================================================================

class TestCreateCommand:
    def test_creates_file(self, tmp_path):
        with patch("src.cli.PROJECT_ROOT", tmp_path):
            exp_dir = tmp_path / "src" / "experiments"
            exp_dir.mkdir(parents=True)
            result = invoke(["create", "my_new_strategy"])
        assert result.exit_code == 0
        created = exp_dir / "my_new_strategy.py"
        assert created.exists()
        content = created.read_text()
        assert "MyNewStrategy" in content
        assert 'name = "my_new_strategy"' in content

    def test_error_if_already_exists(self, tmp_path):
        with patch("src.cli.PROJECT_ROOT", tmp_path):
            exp_dir = tmp_path / "src" / "experiments"
            exp_dir.mkdir(parents=True)
            existing = exp_dir / "dupe.py"
            existing.write_text("# exists")
            result = invoke(["create", "dupe"])
        assert result.exit_code != 0
        assert "already exists" in result.output


# ============================================================================
# submit command
# ============================================================================

class TestSubmitCommand:
    def test_no_cache_shows_error(self, fake_experiments):
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cli.ExperimentCache.get_run", return_value=None),
            patch("src.cli.ExperimentCache.list_runs", return_value=[]),
        ):
            result = invoke(["submit", "fake_exp", "--run", "0"])
        assert result.exit_code != 0
        assert "Missing Cache" in result.output or "No cached run" in result.output

    def test_with_cache_calls_submitter(self, fake_experiments, cached_run_data):
        mock_submitter = MagicMock()
        mock_submitter.submit.return_value = {"status": "ok", "rank": 1}

        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cli.ExperimentCache.get_run", return_value=cached_run_data),
            patch("src.cli.PortfolioSubmitter", return_value=mock_submitter),
        ):
            result = invoke(["submit", "fake_exp", "--run", "0"])
        assert result.exit_code == 0
        mock_submitter.submit.assert_called_once()

    def test_invalid_portfolio_caught(self, fake_experiments, invalid_portfolio_data):
        bad_cached = {
            "portfolio": invalid_portfolio_data,
            "metrics": {},
        }
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cli.ExperimentCache.get_run", return_value=bad_cached),
            patch("src.cli.ExperimentCache.list_runs", return_value=[0]),
        ):
            result = invoke(["submit", "fake_exp", "--run", "0"])
        assert result.exit_code != 0
        assert "invalid" in result.output.lower() or "Error" in result.output

    def test_run_menu_on_multiple_cached(self, fake_experiments, cached_run_data):
        """If multiple cached runs exist, show interactive menu."""
        with (
            patch("src.cli.discover_experiments", return_value=fake_experiments),
            patch("src.cli.ExperimentCache.list_runs", return_value=[0, 1, 2]),
            patch("src.cli.ExperimentCache.get_run", return_value=cached_run_data),
            patch("src.cli.PortfolioSubmitter") as MockSubmit,
        ):
            MockSubmit.return_value.submit.return_value = {"status": "ok"}
            # Simulate user selecting run 0 from menu
            result = invoke(["submit", "fake_exp"], input="0\n")
        assert result.exit_code == 0


# ============================================================================
# completions command
# ============================================================================

class TestCompletionsCommand:
    def test_shows_bash(self):
        result = invoke(["completions"])
        assert result.exit_code == 0
        assert "bash" in result.output.lower()

    def test_shows_zsh(self):
        result = invoke(["completions"])
        assert "zsh" in result.output.lower()

    def test_shows_fish(self):
        result = invoke(["completions"])
        assert "fish" in result.output.lower()
