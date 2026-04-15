from src.experiments.base import Experiment, Portfolio
from src.data_sources.cala import CALADataSource
from src.portfolio import PortfolioValidator
from src.config import TOTAL_BUDGET, MIN_PER_STOCK, MIN_STOCKS


class MyFirstStrategy(Experiment):
    """
    Auto-generated experiment: my_first_strategy

    Strategy:
    - TODO: Describe your research strategy here
    """

    name = "my_first_strategy"
    version = "0.1"

    def __init__(self):
        self.cala = CALADataSource()
        self.data_sources = [self.cala]

    def run(self) -> Portfolio:
        """Execute the strategy once."""
        # TODO: Implement your portfolio allocation logic
        # Example: research companies, score them, allocate budget

        # For now, return a dummy portfolio with equal weights
        num_stocks = MIN_STOCKS
        amount_per_stock = TOTAL_BUDGET / num_stocks

        allocations = {}
        for i in range(num_stocks):
            ticker = f"STOCK{i:02d}"  # Placeholder
            allocations[ticker] = amount_per_stock

        # Normalize to exact budget
        allocations = PortfolioValidator.normalize(allocations)

        return Portfolio(
            allocations=allocations,
            total=sum(allocations.values()),
            num_stocks=len(allocations),
            metadata={"strategy": "my_first_strategy"}
        )
