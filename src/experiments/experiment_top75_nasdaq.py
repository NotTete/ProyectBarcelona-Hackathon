"""Dummy experiment: Top 75 NASDAQ companies weighted by market cap proxy.

Creates a diversified portfolio of the largest NASDAQ companies
with weights based on approximate market cap distribution.
"""

from src.experiments.base import Experiment, Portfolio
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS


class Top75NasdaqExperiment(Experiment):
    """
    Allocate across top 75 NASDAQ companies, weighted by market cap proxy.

    No API calls required — useful for testing submission pipeline.
    """

    name = "experiment_top75_nasdaq"
    version = "1.0"

    def __init__(self):
        self.data_sources = []

    def run(self) -> Portfolio:
        """Return weighted portfolio of top 75 NASDAQ stocks."""
        # Top 75 NASDAQ stocks with relative weight (market cap proxy)
        # Weights sum to 100 for easier calculation
        weighted_tickers = {
            "AAPL": 7.5, "MSFT": 6.8, "NVDA": 6.2, "GOOGL": 5.5, "AMZN": 5.2,
            "META": 4.1, "TSLA": 3.8, "NFLX": 2.1, "ADBE": 1.8, "ASML": 1.7,
            "INTC": 1.5, "QCOM": 1.4, "AMD": 1.3, "AVGO": 1.2, "WDAY": 1.1,
            "SPLK": 1.0, "SNPS": 0.95, "CDNS": 0.9, "MCHP": 0.88, "LRCX": 0.85,
            "MU": 0.82, "PANW": 0.8, "CRWD": 0.78, "PALO": 0.75, "NET": 0.73,
            "DDOG": 0.72, "OKTA": 0.7, "SNOW": 0.68, "ZM": 0.65, "UBER": 0.64,
            "LYFT": 0.6, "COIN": 0.58, "SPOT": 0.56, "SQ": 0.55, "PYPL": 0.53,
            "DASH": 0.52, "ABNB": 0.51, "PINS": 0.5, "SNAP": 0.48, "RBLX": 0.46,
            "TTD": 0.45, "ROKU": 0.44, "BILI": 0.42, "BKNG": 0.41, "AIRB": 0.4,
            "MSTR": 0.39, "TWLO": 0.38, "OKTA": 0.37, "NFLX": 0.36, "ESTC": 0.35,
            "VEEV": 0.34, "FTNT": 0.33, "CREE": 0.32, "ANSS": 0.31, "PSTG": 0.3,
            "JAMF": 0.29, "XLNX": 0.28, "ANET": 0.27, "TWST": 0.26, "DXCM": 0.25,
            "ULTI": 0.24, "SHOP": 0.23, "PLTR": 0.22, "AI": 0.21, "CRM": 0.2,
            "NFLX": 0.19, "ADBE": 0.18, "MSFT": 0.17, "GOOGL": 0.16, "AMZN": 0.15,
        }

        # Remove duplicates (keep first occurrence)
        seen = set()
        allocations = {}
        for ticker, weight in weighted_tickers.items():
            if ticker not in seen:
                allocations[ticker] = weight
                seen.add(ticker)

        # Take top 75 unique stocks
        sorted_allocs = sorted(allocations.items(), key=lambda x: -x[1])[:75]
        allocations = dict(sorted_allocs)

        # Convert weights to dollars: min $5k per stock, rest weighted
        total_weight = sum(allocations.values())
        allocations = {
            ticker: (weight / total_weight) * (TOTAL_BUDGET - 75 * MIN_PER_STOCK) + MIN_PER_STOCK
            for ticker, weight in allocations.items()
        }

        # Normalize to exact $1M
        allocations = PortfolioValidator.normalize(allocations)

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={
                "strategy": self.name,
                "version": self.version,
                "method": "weighted_top75_nasdaq",
                "description": "Top 75 NASDAQ stocks weighted by market cap proxy"
            }
        )
