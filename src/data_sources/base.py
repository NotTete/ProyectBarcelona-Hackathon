"""Abstract base class and shared exceptions for all data sources."""

from abc import ABC, abstractmethod
from typing import Any


class DataSourceError(Exception):
    """Raised when a data source operation fails.

    Attributes:
        source: Name of the data source that raised the error.
        original: The underlying exception, if any.
    """

    def __init__(self, message: str, source: str = "", original: Exception | None = None):
        super().__init__(message)
        self.source = source
        self.original = original

    def __str__(self) -> str:
        base = super().__str__()
        return f"[{self.source}] {base}" if self.source else base


class DataSource(ABC):
    """Abstract base class for all data sources.

    Concrete implementations (CALA, yfinance, SEC, etc.) inherit from this
    and provide typed query methods plus the generic ``query()`` dispatch
    required for Experiment.data_sources compatibility.

    Subclasses SHOULD implement ``search()`` and ``get_entity()``
    in addition to the mandatory ``query()``.
    """

    #: Human-readable identifier, must be unique across registered sources.
    name: str

    @abstractmethod
    def query(self, query_type: str, **kwargs) -> dict[str, Any]:
        """Generic dispatch entrypoint (DataSource interface).

        Args:
            query_type: Source-specific operation name.
            **kwargs: Arguments for the operation.

        Returns:
            Dict with results (schema varies by source and query_type).

        Raises:
            DataSourceError: On API or network failure.
            ValueError: If query_type is not supported.
        """

    def search(self, term: str) -> dict[str, Any]:
        """Keyword/fuzzy search over the data source.

        Args:
            term: Search term or natural language question.

        Returns:
            Dict with ``results`` list and optional metadata.

        Raises:
            DataSourceError: On failure.
            NotImplementedError: If subclass does not override this.
        """
        raise NotImplementedError(f"{self.__class__.__name__} does not implement search()")

    def get_entity(self, entity_id: str) -> dict[str, Any]:
        """Retrieve a single entity by its unique identifier.

        Args:
            entity_id: Source-specific entity UUID or key.

        Returns:
            Complete entity record.

        Raises:
            DataSourceError: On failure.
            NotImplementedError: If subclass does not override this.
        """
        raise NotImplementedError(f"{self.__class__.__name__} does not implement get_entity()")
