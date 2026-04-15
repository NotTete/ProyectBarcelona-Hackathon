"""CALA API data source — verified entity graph for NASDAQ research."""

from typing import Any

import requests
from requests.exceptions import ConnectionError, HTTPError, RequestException, Timeout

from src.config import CALA_API_KEY, CALA_BASE_URL

from .base import DataSource, DataSourceError


class CALADataSource(DataSource):
    """CALA REST API wrapper with session reuse and structured error handling.

    All public methods wrap requests in try/except and raise
    ``DataSourceError`` on failure, so callers never see raw
    ``requests`` exceptions.
    """

    name = "cala"

    def __init__(self, api_key: str | None = None, timeout: int = 30):
        self.api_key = api_key or CALA_API_KEY
        self.base_url = CALA_BASE_URL
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json",
        })

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            response = self.session.post(url, json=payload, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except Timeout as e:
            raise DataSourceError(
                f"Request to {path} timed out after {self.timeout}s",
                source=self.name, original=e,
            ) from e
        except ConnectionError as e:
            raise DataSourceError(
                f"Cannot reach CALA API at {url}",
                source=self.name, original=e,
            ) from e
        except HTTPError as e:
            status = e.response.status_code if e.response is not None else "?"
            body = ""
            if e.response is not None:
                try:
                    body = e.response.json().get("error", e.response.text)
                except Exception:
                    body = e.response.text
            raise DataSourceError(
                f"HTTP {status} from {path}: {body}",
                source=self.name, original=e,
            ) from e
        except RequestException as e:
            raise DataSourceError(str(e), source=self.name, original=e) from e

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except Timeout as e:
            raise DataSourceError(
                f"Request to {path} timed out after {self.timeout}s",
                source=self.name, original=e,
            ) from e
        except ConnectionError as e:
            raise DataSourceError(
                f"Cannot reach CALA API at {url}",
                source=self.name, original=e,
            ) from e
        except HTTPError as e:
            status = e.response.status_code if e.response is not None else "?"
            body = ""
            if e.response is not None:
                try:
                    body = e.response.json().get("error", e.response.text)
                except Exception:
                    body = e.response.text
            raise DataSourceError(
                f"HTTP {status} from {path}: {body}",
                source=self.name, original=e,
            ) from e
        except RequestException as e:
            raise DataSourceError(str(e), source=self.name, original=e) from e

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def knowledge_query(self, query: str) -> dict[str, Any]:
        """Typed structured query using dot-notation.

        Example: ``"companies.exchange=NASDAQ.founded_year>=2020"``

        Args:
            query: Dot-notation query string.

        Returns:
            Response with ``results`` list and entity metadata.

        Raises:
            DataSourceError: On API or network failure.
        """
        return self._post("/knowledge/query", {"input": query})

    def knowledge_search(self, question: str) -> dict[str, Any]:
        """Natural language search (LLM-powered answer with citations).

        Args:
            question: Natural language question.

        Returns:
            Response with ``answer``, ``citations``, and ``sources``.

        Raises:
            DataSourceError: On API or network failure.
        """
        return self._post("/knowledge/search", {"input": question})

    def entity_search(self, name: str) -> dict[str, Any]:
        """Fuzzy name-based lookup for entity discovery.

        Args:
            name: Company, person, or location name.

        Returns:
            List of matching entities with IDs.

        Raises:
            DataSourceError: On API or network failure.
        """
        return self._get("/entities", params={"query": name})

    def retrieve_entity(self, entity_id: str) -> dict[str, Any]:
        """Fetch full entity record by UUID.

        Args:
            entity_id: Entity UUID.

        Returns:
            Complete entity object with all fields.

        Raises:
            DataSourceError: On API or network failure.
        """
        return self._get(f"/entities/{entity_id}")

    # ------------------------------------------------------------------
    # DataSource interface
    # ------------------------------------------------------------------

    def search(self, term: str) -> dict[str, Any]:
        """Implements DataSource.search() via entity_search."""
        return self.entity_search(term)

    def get_entity(self, entity_id: str) -> dict[str, Any]:
        """Implements DataSource.get_entity() via retrieve_entity."""
        return self.retrieve_entity(entity_id)

    def query(self, query_type: str, **kwargs) -> dict[str, Any]:
        """Generic dispatch for DataSource interface compatibility.

        Args:
            query_type: One of ``knowledge_query``, ``knowledge_search``,
                ``entity_search``, ``retrieve_entity``.
            **kwargs: Arguments for the specific query type.

        Returns:
            Query results.

        Raises:
            DataSourceError: On API or network failure.
            ValueError: If query_type is not supported.
        """
        dispatch = {
            "knowledge_query": lambda: self.knowledge_query(kwargs.get("input", "")),
            "knowledge_search": lambda: self.knowledge_search(kwargs.get("input", "")),
            "entity_search": lambda: self.entity_search(kwargs.get("name", "")),
            "retrieve_entity": lambda: self.retrieve_entity(kwargs.get("entity_id", "")),
        }
        if query_type not in dispatch:
            raise ValueError(
                f"Unknown query type: {query_type!r}. "
                f"Valid types: {list(dispatch.keys())}"
            )
        return dispatch[query_type]()
