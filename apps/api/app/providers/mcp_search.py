"""Optional MCP-Server search provider.

The hub keeps DuckDuckGo and the mock catalog. This provider is used only when
MCP_SEARCH_ENABLED is true. Certificate verification stays on. The CA file is
the lab public certificate, and the bearer token comes from the environment.
"""

from __future__ import annotations

import os
import ssl
import time
import uuid
from urllib.parse import urlsplit

import httpx

from app.providers import MockSearchSource, SearchError, SearchHit
from app.providers.web_search import WebSearchSource

_RETRYABLE = {"transport", "timeout", "rate_limited"}


class McpCallError(Exception):
    def __init__(self, code: str, retry_after: float | None = None) -> None:
        super().__init__(code)
        self.code = code
        self.retry_after = retry_after


def enabled() -> bool:
    return os.environ.get("MCP_SEARCH_ENABLED", "").strip().lower() in {"1", "true", "yes"}


def select_finder(live: bool):
    """Return the current hub source, or MCP in front of it when the flag is on."""

    fallback = WebSearchSource() if live else MockSearchSource()
    if not enabled():
        return fallback
    return McpSearchSource(fallback)


def parse_tool_payload(payload: dict) -> dict:
    error = payload.get("error")
    if isinstance(error, dict):
        message = str(error.get("message") or "")
        if "rate limit" in message.lower():
            raise McpCallError("rate_limited", retry_after=_retry_after(message))
        if "401" in message or "unauthorized" in message.lower():
            raise McpCallError("unauthorized")
        raise McpCallError("tool_error")
    result = payload.get("result")
    if not isinstance(result, dict):
        raise McpCallError("invalid_response")
    if result.get("isError"):
        raise McpCallError("tool_error")
    structured = result.get("structuredContent")
    if not isinstance(structured, dict):
        raise McpCallError("invalid_response")
    return structured


def _retry_after(message: str) -> float | None:
    marker = "retry after "
    lowered = message.lower()
    start = lowered.find(marker)
    if start < 0:
        return None
    number = []
    for char in lowered[start + len(marker) :]:
        if char.isdigit() or char == ".":
            number.append(char)
        else:
            break
    if not number:
        return None
    try:
        return float("".join(number))
    except ValueError:
        return None


def _ssl_context(ca_file: str) -> ssl.SSLContext:
    context = ssl.create_default_context(cafile=ca_file)
    if context.verify_mode != ssl.CERT_REQUIRED or not context.check_hostname:
        raise McpCallError("tls")
    return context


class McpClient:
    """Synchronous Streamable HTTP client for the hub process."""

    def __init__(
        self,
        endpoint: str,
        token: str,
        ca_file: str | None = None,
        *,
        timeout: float = 30,
        retries: int = 2,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        cleaned = endpoint.strip()
        parts = urlsplit(cleaned)
        if parts.scheme not in {"http", "https"} or not parts.netloc or parts.username:
            raise McpCallError("invalid_endpoint")
        if len(token) < 16:
            raise McpCallError("invalid_token")
        self.endpoint = cleaned if parts.path.rstrip("/").endswith("/mcp") else cleaned.rstrip("/") + "/mcp"
        self._token = token
        self.timeout = timeout
        self.retries = min(max(retries, 0), 5)
        self._transport = transport
        self._verify: ssl.SSLContext | bool = True
        if parts.scheme == "https" and transport is None:
            if not ca_file or not os.path.isfile(ca_file):
                raise McpCallError("invalid_ca")
            self._verify = _ssl_context(ca_file)

    @classmethod
    def from_env(cls) -> McpClient:
        retries = os.environ.get("MCP_RETRIES", "2").strip() or "2"
        timeout = os.environ.get("MCP_REQUEST_TIMEOUT", "30").strip() or "30"
        return cls(
            os.environ.get("MCP_ENDPOINT", "https://mcp.lab.j3gdigital.com/mcp"),
            os.environ.get("MCP_TOKEN", "").strip(),
            os.environ.get("MCP_CA_FILE", "").strip() or None,
            timeout=float(timeout),
            retries=int(retries),
        )

    def __repr__(self) -> str:
        return f"McpClient(endpoint={self.endpoint!r})"

    def call(self, name: str, arguments: dict) -> dict:
        correlation = str(uuid.uuid4())
        delay = 0.2
        last: McpCallError | None = None
        for attempt in range(self.retries + 1):
            try:
                return self._call_once(name, arguments, correlation)
            except McpCallError as exc:
                last = exc
                if exc.code not in _RETRYABLE or attempt == self.retries:
                    raise
                pause = exc.retry_after if exc.code == "rate_limited" and exc.retry_after else delay
                time.sleep(min(max(pause, 0), 8))
                if exc.code != "rate_limited":
                    delay = min(delay * 2, 5)
        raise last or McpCallError("transport")

    def web_search(self, query: str, limit: int = 8) -> dict:
        return self.call("web_search", {"query": query, "limit": limit})

    def news_search(self, query: str, limit: int = 5) -> dict:
        return self.call("news_search", {"query": query, "limit": limit})

    def academic_search(self, query: str, limit: int = 5) -> dict:
        return self.call("academic_search", {"query": query, "limit": limit})

    def read_webpage(self, url: str) -> dict:
        return self.call("read_webpage", {"url": url})

    def read_pdf(self, url: str) -> dict:
        return self.call("read_pdf", {"url": url})

    def _headers(self, correlation: str) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
            "mcp-correlation-id": correlation,
        }

    def _client(self) -> httpx.Client:
        kwargs: dict = {
            "timeout": self.timeout,
            "follow_redirects": False,
        }
        if self._transport is not None:
            kwargs["transport"] = self._transport
        else:
            kwargs["verify"] = self._verify
        return httpx.Client(**kwargs)

    def _post(self, client: httpx.Client, headers: dict[str, str], payload: dict) -> httpx.Response:
        try:
            response = client.post(self.endpoint, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise McpCallError("timeout") from exc
        except httpx.HTTPError as exc:
            text = str(exc)
            if self._token in text:
                text = text.replace(self._token, "[redacted]")
            if "certificate" in text.lower() or "hostname" in text.lower() or "ssl" in text.lower():
                raise McpCallError("tls") from None
            raise McpCallError("transport") from None
        if self._token and self._token in response.text:
            raise McpCallError("invalid_response")
        if response.status_code == 401:
            raise McpCallError("unauthorized")
        header_wait = response.headers.get("retry-after")
        if response.status_code == 429 or (header_wait and response.status_code >= 400):
            try:
                wait = float(header_wait) if header_wait else 1
            except ValueError:
                wait = 1
            raise McpCallError("rate_limited", retry_after=wait)
        if response.status_code not in {200, 202}:
            raise McpCallError("transport")
        return response

    def _call_once(self, name: str, arguments: dict, correlation: str) -> dict:
        headers = self._headers(correlation)
        with self._client() as client:
            opened = self._post(
                client,
                headers,
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "initialize",
                    "params": {
                        "protocolVersion": "2025-06-18",
                        "capabilities": {},
                        "clientInfo": {"name": "j3g-agent-hub", "version": "1"},
                    },
                },
            )
            session = opened.headers.get("mcp-session-id")
            if session:
                headers["mcp-session-id"] = session
            self._post(client, headers, {"jsonrpc": "2.0", "method": "notifications/initialized"})
            response = self._post(
                client,
                headers,
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": name, "arguments": arguments},
                },
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise McpCallError("invalid_response") from exc
        if not isinstance(payload, dict):
            raise McpCallError("invalid_response")
        parsed = parse_tool_payload(payload)
        parsed["correlation_id"] = correlation
        return parsed


def _search_hits(data: dict) -> list[SearchHit]:
    if data.get("status") == "error":
        code = str(data.get("error_code") or "tool_error")
        if code in {"provider_unavailable", "provider_timeout"}:
            raise McpCallError(code)
        if code == "invalid_query":
            raise SearchError("Write what to look for before searching.")
        raise McpCallError("tool_error")
    hits: list[SearchHit] = []
    for item in data.get("results") or []:
        url = str(item.get("url") or "")
        if not url:
            continue
        hits.append(
            SearchHit(
                title=str(item.get("title") or url)[:300],
                summary=str(item.get("description") or item.get("title") or "")[:500],
                url=url,
                source="mcp",
                published_at=None,
                metadata={
                    "live": True,
                    "simulated": False,
                    "untrusted": True,
                    "provider": item.get("provider"),
                    "domain": item.get("domain"),
                    "retrieved_at": item.get("retrieved_at"),
                    "correlation_id": data.get("correlation_id"),
                    "citation": url,
                    "data_notice": data.get("data_notice"),
                },
            )
        )
    return hits


class McpSearchSource:
    """Try MCP web search, then the hub's existing source."""

    name = "mcp"

    def __init__(self, fallback, client: McpClient | None = None) -> None:
        self.fallback = fallback
        self.client = client
        self.last_provider = getattr(fallback, "name", "web")

    def search(self, agent_type: str, query: str) -> list[SearchHit]:
        text = (query or "").strip()
        if not text:
            raise SearchError("Write what to look for before searching.")
        if "force-source-failure" in text.lower():
            raise SearchError("The search source was asked to fail.")
        try:
            data = self._client().web_search(text[:200], 8)
            hits = _search_hits(data)
        except SearchError:
            raise
        except (McpCallError, httpx.HTTPError):
            hits = []
        if hits:
            self.last_provider = self.name
            return hits
        return self._after_mcp(agent_type, text)

    def _after_mcp(self, agent_type: str, text: str) -> list[SearchHit]:
        """Use the live provider, or demo fixtures only when that is the configured fallback.

        A live fallback that fails or returns nothing becomes an empty result.
        It does not continue on to mock listings.
        """

        if isinstance(self.fallback, MockSearchSource):
            self.last_provider = "mock"
            return self.fallback.search(agent_type, text)
        try:
            hits = self.fallback.search(agent_type, text)
        except SearchError:
            self.last_provider = "none"
            return []
        if not hits:
            self.last_provider = "none"
            return []
        self.last_provider = getattr(self.fallback, "name", "web")
        return hits

    def _client(self) -> McpClient:
        if self.client is None:
            self.client = McpClient.from_env()
        return self.client
