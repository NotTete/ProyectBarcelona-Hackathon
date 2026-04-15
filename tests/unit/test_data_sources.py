"""Unit tests for data source classes — all HTTP calls mocked."""

import pytest
from unittest.mock import MagicMock
import requests

from src.data_sources.base import DataSource, DataSourceError
from src.data_sources.cala import CALADataSource


# ---------------------------------------------------------------------------
# DataSourceError
# ---------------------------------------------------------------------------

class TestDataSourceError:
    def test_message_without_source(self):
        err = DataSourceError("something went wrong")
        assert "something went wrong" in str(err)

    def test_message_with_source(self):
        err = DataSourceError("timeout", source="cala")
        assert "[cala]" in str(err)
        assert "timeout" in str(err)

    def test_message_without_source_has_no_brackets(self):
        err = DataSourceError("bare error")
        assert "[" not in str(err)

    def test_original_stored(self):
        original = ValueError("root cause")
        err = DataSourceError("wrapped", source="cala", original=original)
        assert err.original is original

    def test_original_defaults_to_none(self):
        err = DataSourceError("msg")
        assert err.original is None

    def test_source_stored(self):
        err = DataSourceError("msg", source="my_source")
        assert err.source == "my_source"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def cala():
    """CALADataSource with a patched Session — no real HTTP calls."""
    ds = CALADataSource(api_key="test-key")
    ds.session = MagicMock()
    return ds


def _mock_ok(json_data: dict | list) -> MagicMock:
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = json_data
    resp.raise_for_status.return_value = None
    return resp


def _mock_http_error(status_code: int, body: dict | None = None) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = body or {"error": f"HTTP {status_code}"}
    http_err = requests.exceptions.HTTPError(response=resp)
    resp.raise_for_status.side_effect = http_err
    return resp


# ---------------------------------------------------------------------------
# knowledge_query
# ---------------------------------------------------------------------------

class TestKnowledgeQuery:
    def test_returns_results(self, cala):
        cala.session.post.return_value = _mock_ok({"results": [{"ticker": "AAPL"}]})
        result = cala.knowledge_query("companies.exchange=NASDAQ")
        assert result["results"][0]["ticker"] == "AAPL"

    def test_posts_to_knowledge_query_path(self, cala):
        cala.session.post.return_value = _mock_ok({})
        cala.knowledge_query("test.query")
        url = cala.session.post.call_args[0][0]
        assert "/knowledge/query" in url

    def test_sends_input_in_body(self, cala):
        cala.session.post.return_value = _mock_ok({})
        cala.knowledge_query("my.query")
        payload = cala.session.post.call_args[1]["json"]
        assert payload["input"] == "my.query"


# ---------------------------------------------------------------------------
# knowledge_search
# ---------------------------------------------------------------------------

class TestKnowledgeSearch:
    def test_returns_answer(self, cala):
        cala.session.post.return_value = _mock_ok({"answer": "AAPL is $200"})
        result = cala.knowledge_search("What is AAPL worth?")
        assert "AAPL" in result["answer"]

    def test_posts_to_knowledge_search_path(self, cala):
        cala.session.post.return_value = _mock_ok({})
        cala.knowledge_search("question")
        url = cala.session.post.call_args[0][0]
        assert "/knowledge/search" in url

    def test_sends_input_in_body(self, cala):
        cala.session.post.return_value = _mock_ok({})
        cala.knowledge_search("my question")
        payload = cala.session.post.call_args[1]["json"]
        assert payload["input"] == "my question"


# ---------------------------------------------------------------------------
# entity_search
# ---------------------------------------------------------------------------

class TestEntitySearch:
    def test_returns_entities(self, cala):
        cala.session.get.return_value = _mock_ok([{"id": "abc", "name": "Apple"}])
        result = cala.entity_search("Apple")
        assert result[0]["name"] == "Apple"

    def test_gets_entities_path(self, cala):
        cala.session.get.return_value = _mock_ok([])
        cala.entity_search("Tesla")
        url = cala.session.get.call_args[0][0]
        assert "/entities" in url

    def test_passes_query_param(self, cala):
        cala.session.get.return_value = _mock_ok([])
        cala.entity_search("Tesla")
        params = cala.session.get.call_args[1]["params"]
        assert params["query"] == "Tesla"


# ---------------------------------------------------------------------------
# retrieve_entity
# ---------------------------------------------------------------------------

class TestRetrieveEntity:
    def test_returns_entity(self, cala):
        cala.session.get.return_value = _mock_ok({"id": "uuid-123", "name": "Apple Inc."})
        result = cala.retrieve_entity("uuid-123")
        assert result["name"] == "Apple Inc."

    def test_entity_id_in_url(self, cala):
        cala.session.get.return_value = _mock_ok({})
        cala.retrieve_entity("my-uuid")
        url = cala.session.get.call_args[0][0]
        assert "my-uuid" in url


# ---------------------------------------------------------------------------
# Error handling
# ---------------------------------------------------------------------------

class TestCALAErrorHandling:
    def test_timeout_raises_datasource_error(self, cala):
        cala.session.post.side_effect = requests.exceptions.Timeout()
        with pytest.raises(DataSourceError) as exc_info:
            cala.knowledge_query("any")
        assert exc_info.value.source == "cala"
        assert isinstance(exc_info.value.original, requests.exceptions.Timeout)

    def test_connection_error_raises_datasource_error(self, cala):
        cala.session.post.side_effect = requests.exceptions.ConnectionError()
        with pytest.raises(DataSourceError) as exc_info:
            cala.knowledge_search("any")
        assert exc_info.value.source == "cala"

    def test_http_401_raises_datasource_error_with_status(self, cala):
        cala.session.post.return_value = _mock_http_error(401, {"error": "Unauthorized"})
        with pytest.raises(DataSourceError) as exc_info:
            cala.knowledge_query("any")
        assert "401" in str(exc_info.value)

    def test_http_500_raises_datasource_error(self, cala):
        cala.session.post.return_value = _mock_http_error(500)
        with pytest.raises(DataSourceError):
            cala.knowledge_search("any")

    def test_get_timeout_raises_datasource_error(self, cala):
        cala.session.get.side_effect = requests.exceptions.Timeout()
        with pytest.raises(DataSourceError):
            cala.entity_search("Apple")

    def test_unknown_query_type_raises_value_error(self, cala):
        with pytest.raises(ValueError, match="Unknown query type"):
            cala.query("nonexistent_type")


# ---------------------------------------------------------------------------
# query() dispatch
# ---------------------------------------------------------------------------

class TestQueryDispatch:
    def test_dispatches_knowledge_query(self, cala):
        cala.session.post.return_value = _mock_ok({"results": []})
        cala.query("knowledge_query", input="test")
        assert cala.session.post.called

    def test_dispatches_knowledge_search(self, cala):
        cala.session.post.return_value = _mock_ok({"answer": ""})
        cala.query("knowledge_search", input="question")
        assert cala.session.post.called

    def test_dispatches_entity_search(self, cala):
        cala.session.get.return_value = _mock_ok([])
        cala.query("entity_search", name="Apple")
        assert cala.session.get.called

    def test_dispatches_retrieve_entity(self, cala):
        cala.session.get.return_value = _mock_ok({})
        cala.query("retrieve_entity", entity_id="uuid-abc")
        url = cala.session.get.call_args[0][0]
        assert "uuid-abc" in url

    def test_error_message_includes_valid_types(self, cala):
        with pytest.raises(ValueError) as exc_info:
            cala.query("bad_type")
        assert "knowledge_query" in str(exc_info.value)


# ---------------------------------------------------------------------------
# DataSource interface (search / get_entity)
# ---------------------------------------------------------------------------

class TestDataSourceInterface:
    def test_search_delegates_to_entity_search(self, cala):
        cala.session.get.return_value = _mock_ok([])
        cala.search("Apple")
        url = cala.session.get.call_args[0][0]
        assert "/entities" in url

    def test_get_entity_delegates_to_retrieve_entity(self, cala):
        cala.session.get.return_value = _mock_ok({"id": "x"})
        result = cala.get_entity("x")
        assert result["id"] == "x"

    def test_cala_is_datasource_subclass(self):
        assert issubclass(CALADataSource, DataSource)

    def test_cala_has_name(self):
        ds = CALADataSource(api_key="k")
        assert ds.name == "cala"
