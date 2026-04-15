from abc import ABC, abstractmethod
from typing import Any, Dict


class DataSource(ABC):
    """Abstract base class for all data sources.

    Implementations (e.g., CALA, yfinance, SEC) inherit from this
    and provide concrete implementations of query().
    """

    name: str

    @abstractmethod
    def query(self, *args, **kwargs) -> Dict[str, Any]:
        """Execute a query against the data source.

        Returns:
            Dictionary with query results (schema varies by source)
        """
        pass
