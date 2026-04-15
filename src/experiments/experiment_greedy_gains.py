import csv
import os
from src.experiments.base import Experiment, Portfolio
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_STOCKS, MIN_PER_STOCK, MAX_PER_STOCK


class GreedyGainsExperiment(Experiment):
    """Greedy allocation strategy: concentrate max allocation in highest-gain stocks.

    Sorts NASDAQ stocks by pct_gain (descending) and greedily assigns capital:
    - Top stock gets max allowed ($755k, leaving $5k each for 49 others)
    - Remaining stocks get minimum required ($5k each)
    - Maintains exactly 50 stocks and $1M budget
    """

    name = "experiment_greedy_gains"
    version = "1.0"

    def __init__(self):
        self.data_sources = []
        # CSV path: from experiment file -> up to ProjectBarcelona -> nasdaq_gains.csv
        self.csv_path = os.path.join(
            os.path.dirname(__file__), "../../nasdaq_gains.csv"
        )

    def run(self) -> Portfolio:
        # 1. Load and filter CSV: skip bad price_ref, parse pct_gain
        rows = []
        with open(self.csv_path) as f:
            for row in csv.DictReader(f):
                try:
                    price_ref = float(row["price_ref"])
                    # Skip zero or negative reference prices (invalid %)
                    if price_ref <= 0:
                        continue
                    # Parse pct_gain: strip %, comma thousands, leading +
                    pct_str = row["pct_gain"].replace("%", "").replace(",", "").replace("+", "")
                    pct = float(pct_str)
                    rows.append((row["ticker"].strip(), pct))
                except (ValueError, KeyError):
                    continue

        # 2. Sort by pct_gain descending, take top MIN_STOCKS (exactly 50)
        rows.sort(key=lambda x: x[1], reverse=True)
        selected = rows[:MIN_STOCKS]
        tickers = [t for t, _ in selected]
        gains = [g for _, g in selected]

        # 3. Greedy allocation: max to top, minimum to rest
        n = len(tickers)
        allocations = {}
        budget = TOTAL_BUDGET

        for i, ticker in enumerate(tickers):
            # Amount needed for remaining stocks at minimum
            remaining_needed = (n - i - 1) * MIN_PER_STOCK
            # Allocate: up to max, but leave enough for minimums of others
            alloc = min(MAX_PER_STOCK, budget - remaining_needed)
            # Ensure at least minimum
            alloc = max(MIN_PER_STOCK, alloc)
            allocations[ticker] = alloc
            budget -= alloc

        # 4. Normalize to hit exact $1M (handles rounding)
        allocations = PortfolioValidator.normalize(allocations)

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={
                "strategy": "greedy_gains",
                "version": self.version,
                "top_stock": tickers[0],
                "top_gain_pct": gains[0],
                "top_allocation": allocations[tickers[0]],
            },
        )
