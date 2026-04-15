"""Shared pytest fixtures for all tests."""

import json
import pytest
from pathlib import Path

from src.experiments.base import Experiment, Portfolio

FIXTURES = Path(__file__).parent / "tests" / "fixtures"


@pytest.fixture
def valid_portfolio_data() -> dict:
    return json.loads((FIXTURES / "portfolio_valid.json").read_text())


@pytest.fixture
def invalid_portfolio_data() -> dict:
    return json.loads((FIXTURES / "portfolio_invalid.json").read_text())


@pytest.fixture
def backtester_results() -> dict:
    return json.loads((FIXTURES / "backtester_results.json").read_text())


@pytest.fixture
def cached_run_data() -> dict:
    return json.loads((FIXTURES / "cached_run.json").read_text())


@pytest.fixture
def fake_experiment_class(valid_portfolio_data):
    """A deterministic fake Experiment backed by real fixture data."""

    portfolio_data = valid_portfolio_data

    class FakeExp(Experiment):
        name = "fake_exp"
        version = "1.0"
        data_sources = []

        def run(self) -> Portfolio:
            return Portfolio(
                allocations=portfolio_data["allocations"],
                total=portfolio_data["total"],
                num_stocks=portfolio_data["num_stocks"],
                metadata=portfolio_data["metadata"],
            )

    return FakeExp


@pytest.fixture
def fake_experiments(fake_experiment_class):
    """Dict of fake experiments for inject into discover_experiments mock."""
    return {"fake_exp": fake_experiment_class}
