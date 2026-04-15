import requests
from typing import Any, Dict, Optional
from .base import DataSource
from src.config import CALA_BASE_URL, CALA_API_KEY


class CALADataSource(DataSource):
    """CALA API data source for verified entity graph queries.

    Provides access to CALA's structured company, person, and market data.
    """

    name = "cala"

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or CALA_API_KEY
        self.base_url = CALA_BASE_URL
        self.session = requests.Session()
        self.session.headers.update({
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json"
        })

    def knowledge_query(self, query: str) -> Dict[str, Any]:
        """Execute a typed structured query using dot-notation.

        Example: "startups.location=Spain.funding>10M.funding<50M"

        Args:
            query: Dot-notation query string

        Returns:
            Response with results list and entity metadata
        """
        url = f"{self.base_url}/knowledge/query"
        payload = {"input": query}
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    def knowledge_search(self, question: str) -> Dict[str, Any]:
        """Execute a natural language question.

        Returns LLM-powered answer with citations and sources.

        Args:
            question: Natural language question

        Returns:
            Response with answer, citations, and sources
        """
        url = f"{self.base_url}/knowledge/search"
        payload = {"input": question}
        response = self.session.post(url, json=payload)
        response.raise_for_status()
        return response.json()

    def entity_search(self, name: str) -> Dict[str, Any]:
        """Fuzzy name-based lookup for entity discovery.

        Args:
            name: Company, person, or location name

        Returns:
            List of matching entities with IDs
        """
        url = f"{self.base_url}/entities"
        params = {"query": name}
        response = self.session.get(url, params=params)
        response.raise_for_status()
        return response.json()

    def retrieve_entity(self, entity_id: str) -> Dict[str, Any]:
        """Fetch full entity record by UUID.

        Args:
            entity_id: Entity UUID

        Returns:
            Complete entity object with all fields
        """
        url = f"{self.base_url}/entities/{entity_id}"
        response = self.session.get(url)
        response.raise_for_status()
        return response.json()

    def query(self, query_type: str, **kwargs) -> Dict[str, Any]:
        """Generic query dispatch (for DataSource interface compatibility).

        Args:
            query_type: One of "knowledge_query", "knowledge_search", "entity_search", "retrieve_entity"
            **kwargs: Arguments for the specific query type

        Returns:
            Query results
        """
        if query_type == "knowledge_query":
            return self.knowledge_query(kwargs.get("input", ""))
        elif query_type == "knowledge_search":
            return self.knowledge_search(kwargs.get("input", ""))
        elif query_type == "entity_search":
            return self.entity_search(kwargs.get("name", ""))
        elif query_type == "retrieve_entity":
            return self.retrieve_entity(kwargs.get("entity_id", ""))
        else:
            raise ValueError(f"Unknown query type: {query_type}")
