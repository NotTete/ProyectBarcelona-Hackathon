"""Demo experiment: Simple equal-weight portfolio allocation (no API calls).

This is a minimal example that demonstrates the framework without requiring
CALA or Anthropic API calls. Useful for testing the CLI and caching logic.
"""

import random
from src.experiments.base import Experiment, Portfolio
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS


class DemoSimpleExperiment(Experiment):
    """
    Simple demo: allocate equally across random NASDAQ tickers.

    No API calls required — useful for testing the framework.
    """

    name = "experiment_demo_simple"
    version = "0.1"

    def __init__(self):
        self.data_sources = []

    def run(self) -> Portfolio:
        """Return a simple equal-weight portfolio."""
        # Random NASDAQ tickers (hardcoded, no API call)
        tickers = [
            "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA",
            "TSLA", "META", "NFLX", "ADBE", "CSCO",
            "INTC", "AMD", "IBM", "CRM", "ORACLE",
            "SAP", "QCOM", "MU", "ASML", "LRCX",
            "AVGO", "WDAY", "SPLK", "SNPS", "CDNS",
            "SNOW", "DDOG", "OKTA", "NET", "ZM",
            "UBER", "LYFT", "AIRB", "DASH", "SPOT",
            "SQ", "PYPL", "COIN", "MSTR", "ROKU",
            "TTWO", "EA", "RBLX", "U", "ABNB",
            "PINS", "SNAP", "BYND", "NIO", "XPEV",
            "LI", "TCEHY", "BABA", "PDD", "NTES",
        ]

        # Select random MIN_STOCKS
        selected = random.sample(tickers, k=MIN_STOCKS)

        # Allocate equally
        amount_per_stock = TOTAL_BUDGET / MIN_STOCKS
        allocations = {ticker: amount_per_stock for ticker in selected}

        # Normalize (ensures exact TOTAL_BUDGET)
        allocations = PortfolioValidator.normalize(allocations)

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={
                "strategy": self.name,
                "version": self.version,
                "method": "equal_weight"
            }
        )
