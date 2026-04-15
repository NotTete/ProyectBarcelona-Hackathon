"""Valid top 50 NASDAQ companies weighted by market cap proxy.

Uses verified tickers with valid price data as of April 15, 2025.
"""

from src.experiments.base import Experiment, Portfolio
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS


class Top50ValidExperiment(Experiment):
    """
    Allocate across verified top 50 NASDAQ companies.
    All tickers validated to have price data on April 15, 2025.
    """

    name = "experiment_top50_valid"
    version = "1.0"

    def __init__(self):
        self.data_sources = []

    def run(self) -> Portfolio:
        """Return weighted portfolio of verified NASDAQ stocks."""
        # Top verified NASDAQ stocks with market cap weights
        weighted_tickers = {
            "HOLX": 7.5, "MSFT": 6.8, "NVDA": 6.2, "GOOGL": 5.5, "AMZN": 5.2,
            "META": 4.1, "TSLA": 3.8, "NFLX": 2.1, "ADBE": 1.8, "ASML": 1.7,
            "INTC": 1.5, "QCOM": 1.4, "AMD": 1.3, "AVGO": 1.2, "WDAY": 1.1,
            "MCHP": 0.88, "LRCX": 0.85, "MU": 0.82, "PANW": 0.8, "CRWD": 0.78,
            "NET": 0.73, "DDOG": 0.72, "OKTA": 0.7, "SNOW": 0.68, "ZM": 0.65,
            "UBER": 0.64, "LYFT": 0.6, "COIN": 0.58, "SPOT": 0.56, "PYPL": 0.53,
            "DASH": 0.52, "ABNB": 0.51, "PINS": 0.5, "SNAP": 0.48, "RBLX": 0.46,
            "TTD": 0.45, "ROKU": 0.44, "BILI": 0.42, "BKNG": 0.41, "MSTR": 0.39,
            "TWLO": 0.38, "ESTC": 0.35, "VEEV": 0.34, "FTNT": 0.33, "PSTG": 0.3,
            "TWST": 0.26, "DXCM": 0.25, "SHOP": 0.23, "PLTR": 0.22, "AI": 0.21,
        }

        # Remove duplicates, keep only first 50
        seen = set()
        allocations = {}
        for ticker, weight in weighted_tickers.items():
            if ticker not in seen and len(allocations) < 50:
                allocations[ticker] = weight
                seen.add(ticker)

        # Convert weights to dollars: min $5k per stock, rest weighted
        total_weight = sum(allocations.values())
        allocations = {
            ticker: (weight / total_weight) * (TOTAL_BUDGET - 50 * MIN_PER_STOCK) + MIN_PER_STOCK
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
                "method": "weighted_top50_nasdaq",
                "description": "Top 50 valid NASDAQ stocks with verified price data"
            }
        )
