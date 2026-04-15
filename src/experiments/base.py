from abc import ABC, abstractmethod
from typing import Any, Dict, List
from dataclasses import dataclass
from src.data_sources.base import DataSource


@dataclass
class Portfolio:
    """Portfolio allocation result.

    Attributes:
        allocations: Dict mapping ticker -> amount (USD)
        total: Total allocated (should equal TOTAL_BUDGET)
        num_stocks: Number of stocks in portfolio
        metadata: Additional experiment-specific data
    """
    allocations: Dict[str, float]
    total: float
    num_stocks: int
    metadata: Dict[str, Any]


class Experiment(ABC):
    """Abstract base class for all experiments.

    Each experiment implements a strategy for researching and allocating
    a portfolio using one or more data sources.
    """

    name: str
    version: str
    data_sources: List[DataSource]

    @abstractmethod
    def run(self) -> Portfolio:
        """Execute the experiment once and return a portfolio allocation.

        Returns:
            Portfolio with allocations
        """
        pass
