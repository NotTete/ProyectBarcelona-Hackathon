"""Static universe of valid NASDAQ tickers for April 2025."""

import json
from pathlib import Path
from typing import Any

from .base import DataSource, DataSourceError

_DEFAULT_PATH = Path(__file__).parent.parent.parent / "data" / "companies_april_2025.json"


class UniverseDataSource(DataSource):
    """Loaded from data/companies_april_2025.json — 2831 valid NASDAQ tickers.

    Provides fast set-based membership checks and filtered views.
    No network calls; purely local.
    """

    name = "universe"

    def __init__(self, path: Path | str | None = None):
        p = Path(path) if path else _DEFAULT_PATH
        try:
            data = json.loads(p.read_text())
        except FileNotFoundError as e:
            raise DataSourceError(
                f"Universe file not found: {p}", source=self.name, original=e
            ) from e
        except json.JSONDecodeError as e:
            raise DataSourceError(
                f"Invalid JSON in universe file: {p}", source=self.name, original=e
            ) from e

        self._ids: list[str] = data["ids"]
        self._set: set[str] = set(self._ids)
        self.count: int = data["count"]

    # ------------------------------------------------------------------
    # Primary interface
    # ------------------------------------------------------------------

    def get_universe(self) -> list[str]:
        """Return all valid ticker symbols (order preserved from file)."""
        return list(self._ids)

    def is_valid(self, ticker: str) -> bool:
        """True if ticker is in the April 2025 universe."""
        return ticker.upper() in self._set

    def filter(self, tickers: list[str]) -> list[str]:
        """Return only tickers that exist in the universe."""
        return [t for t in tickers if t.upper() in self._set]

    # ------------------------------------------------------------------
    # DataSource interface
    # ------------------------------------------------------------------

    def search(self, term: str) -> dict[str, Any]:
        """Substring search over ticker symbols."""
        term = term.upper()
        matches = [t for t in self._ids if term in t]
        return {"results": matches, "count": len(matches)}

    def get_entity(self, entity_id: str) -> dict[str, Any]:
        """Check membership and return ticker info."""
        ticker = entity_id.upper()
        if ticker not in self._set:
            raise DataSourceError(
                f"Ticker {ticker!r} not in April 2025 universe", source=self.name
            )
        return {"ticker": ticker, "in_universe": True}

    def query(self, query_type: str, **kwargs) -> dict[str, Any]:
        """Generic dispatch.

        query_types:
            ``get_universe``   — returns {ids, count}
            ``is_valid``       — kwargs: ticker → {ticker, valid}
            ``filter``         — kwargs: tickers (list) → {tickers, count}
            ``search``         — kwargs: term → {results, count}
        """
        if query_type == "get_universe":
            return {"ids": self._ids, "count": self.count}
        if query_type == "is_valid":
            ticker = kwargs.get("ticker", "")
            return {"ticker": ticker, "valid": self.is_valid(ticker)}
        if query_type == "filter":
            tickers = kwargs.get("tickers", [])
            result = self.filter(tickers)
            return {"tickers": result, "count": len(result)}
        if query_type == "search":
            return self.search(kwargs.get("term", ""))
        raise ValueError(
            f"Unknown query type: {query_type!r}. "
            f"Valid: get_universe, is_valid, filter, search"
        )
