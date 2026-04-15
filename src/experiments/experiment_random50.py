"""Random 50 companies from the April 2025 universe with random weights."""

import random

from src.experiments.base import Experiment, Portfolio
from src.data_sources.universe import UniverseDataSource
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK


class Random50Experiment(Experiment):
    """Pick 50 random tickers from the universe, allocate with random weights."""

    name = "experiment_random50"
    version = "1.0"

    def __init__(self):
        self.universe = UniverseDataSource()
        self.data_sources = [self.universe]

    def run(self) -> Portfolio:
        tickers = random.sample(self.universe.get_universe(), 50)

        # Random weights in [1, 100]
        weights = [random.uniform(1, 100) for _ in tickers]
        total_weight = sum(weights)

        remaining = TOTAL_BUDGET - 50 * MIN_PER_STOCK
        allocations = {
            ticker: MIN_PER_STOCK + (w / total_weight) * remaining
            for ticker, w in zip(tickers, weights)
        }

        allocations = PortfolioValidator.normalize(allocations)

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={
                "strategy": self.name,
                "version": self.version,
                "method": "random_uniform",
            },
        )
