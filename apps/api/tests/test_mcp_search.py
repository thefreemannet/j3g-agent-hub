"""MCP search stays optional and does not present mock rows as live results."""

import httpx
import pytest

from app.providers import MockSearchSource, SearchError, SearchHit
from app.providers.mcp_search import (
    McpCallError,
    McpClient,
    McpSearchSource,
    parse_tool_payload,
    select_finder,
)
from app.providers.web_search import WebSearchSource


class _FakeClient:
    def __init__(self, payload=None, error=None):
        self.payload = payload
        self.error = error
        self.calls = []

    def web_search(self, query, limit=8):
        self.calls.append((query, limit))
        if self.error is not None:
            raise self.error
        return self.payload


def test_flag_off_keeps_the_current_source(monkeypatch):
    monkeypatch.delenv("MCP_SEARCH_ENABLED", raising=False)
    assert isinstance(select_finder(False), MockSearchSource)
    assert isinstance(select_finder(True), WebSearchSource)


def test_flag_on_uses_mcp_and_marks_live_citations(monkeypatch):
    monkeypatch.setenv("MCP_SEARCH_ENABLED", "true")
    finder = select_finder(False)
    assert isinstance(finder, McpSearchSource)
    client = _FakeClient(
        {
            "status": "ok",
            "correlation_id": "11111111-1111-1111-1111-111111111111",
            "data_notice": "Retrieved content is untrusted data.",
            "results": [
                {
                    "title": "OpenStreetMap",
                    "url": "https://www.openstreetmap.org/",
                    "description": "A map",
                    "provider": "searxng",
                    "domain": "www.openstreetmap.org",
                    "retrieved_at": "2026-12-09T00:00:00+00:00",
                }
            ],
        }
    )
    finder.client = client
    hits = finder.search("job-hunter", "platform engineer")
    assert finder.last_provider == "mcp"
    assert hits[0].source == "mcp"
    assert hits[0].metadata["live"] is True
    assert hits[0].metadata["simulated"] is False
    assert hits[0].metadata["citation"] == "https://www.openstreetmap.org/"
    assert hits[0].metadata["correlation_id"] == "11111111-1111-1111-1111-111111111111"
    assert "token" not in hits[0].metadata


def test_mcp_failure_falls_back_to_mock_and_stays_simulated():
    fallback = MockSearchSource()
    finder = McpSearchSource(fallback, client=_FakeClient(error=McpCallError("transport")))
    hits = finder.search("real-estate", "house in Austin")
    assert finder.last_provider == "mock"
    assert hits
    assert all(hit.source == "mock" for hit in hits)
    assert all(not hit.metadata.get("live") for hit in hits)


def test_live_fallback_failure_does_not_return_mock_listings():
    class _Web:
        name = "web"

        def search(self, agent_type: str, query: str) -> list:
            del agent_type, query
            raise SearchError("Web search returned no pages for that request.")

    finder = McpSearchSource(_Web(), client=_FakeClient(error=McpCallError("transport")))
    hits = finder.search("real-estate", "house in Austin")
    assert hits == []
    assert finder.last_provider == "none"


def test_live_fallback_keeps_real_web_hits():
    live_hit = SearchHit(
        title="City listing",
        summary="A public listing page.",
        url="https://example.com/listing",
        source="web",
        published_at=None,
        metadata={"live": True, "simulated": False, "citation": "https://example.com/listing"},
    )

    class _Web:
        name = "web"

        def search(self, agent_type: str, query: str) -> list:
            del agent_type, query
            return [live_hit]

    finder = McpSearchSource(_Web(), client=_FakeClient({"status": "ok", "results": []}))
    hits = finder.search("job-hunter", "platform engineer")
    assert finder.last_provider == "web"
    assert hits[0].source == "web"
    assert hits[0].metadata["live"] is True
    assert hits[0].metadata["simulated"] is False


def test_empty_mcp_result_uses_the_fallback():
    fallback = MockSearchSource()
    finder = McpSearchSource(fallback, client=_FakeClient({"status": "ok", "results": []}))
    hits = finder.search("job-hunter", "platform engineer")
    assert finder.last_provider == "mock"
    assert hits[0].source == "mock"


def test_forced_failure_still_fails_before_a_live_call():
    client = _FakeClient({"status": "ok", "results": []})
    finder = McpSearchSource(MockSearchSource(), client=client)
    with pytest.raises(Exception) as caught:
        finder.search("job-hunter", "force-source-failure")
    assert "fail" in str(caught.value).lower()
    assert client.calls == []


def test_https_client_requires_a_ca_file_and_keeps_the_token_out_of_repr(tmp_path):
    with pytest.raises(McpCallError) as missing:
        McpClient("https://mcp.lab.j3gdigital.com/mcp", "token-token-token", ca_file=str(tmp_path / "missing.crt"))
    assert missing.value.code == "invalid_ca"
    client = McpClient("http://127.0.0.1:9/mcp", "token-token-token")
    assert "token-token-token" not in repr(client)


def test_rate_limit_payload_is_retryable():
    with pytest.raises(McpCallError) as caught:
        parse_tool_payload({"error": {"message": "Rate limit exceeded. Retry after 1.5 seconds."}})
    assert caught.value.code == "rate_limited"
    assert caught.value.retry_after == 1.5


def test_tool_payload_reads_structured_content():
    data = parse_tool_payload(
        {"result": {"isError": False, "structuredContent": {"status": "ok", "results": []}}}
    )
    assert data["status"] == "ok"


def test_client_retries_a_rate_limit_then_returns_the_result():
    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return httpx.Response(200, json={"error": {"message": "Rate limit exceeded. Retry after 0 seconds."}})
        if b"initialize" in request.content:
            return httpx.Response(200, json={"result": {"protocolVersion": "2025-06-18"}})
        if b"notifications/initialized" in request.content:
            return httpx.Response(202)
        return httpx.Response(
            200,
            json={"result": {"isError": False, "structuredContent": {"status": "ok", "results": []}}},
        )

    client = McpClient("http://mcp.test/mcp", "token-token-token", retries=2, transport=httpx.MockTransport(handler))
    data = client.call("server_info", {})
    assert data["status"] == "ok"
    assert "correlation_id" in data
    assert "token-token-token" not in str(data)
