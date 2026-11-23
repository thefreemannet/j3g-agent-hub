"""Model providers.

The live default is mock. Ollama is a private consumer of the configured host.
Prune stays off unless it is explicitly enabled and has a key. A failed Prune
call does not switch to another provider.
"""

import threading
from urllib.parse import urlparse

import httpx

from app.core.config import Settings
from app.core.errors import AppError
from app.core.ssrf import validate_outbound_url


class MockModelProvider:
    name = "mock"

    def complete(self, prompt: str) -> str:
        del prompt
        return "Mock model. No inference server was contacted."


class OllamaModelProvider:
    name = "ollama"

    def __init__(self, settings: Settings, client=None, gate: threading.BoundedSemaphore | None = None) -> None:
        self.settings = settings
        self.client = client or httpx.Client(timeout=settings.agent_timeout_seconds)
        self.gate = gate or threading.BoundedSemaphore(max(1, settings.ollama_max_concurrency))
        self.wait = min(1.0, settings.agent_timeout_seconds)

    def _url(self, path: str) -> str:
        base = self.settings.ollama_base_url.rstrip("/")
        host = urlparse(base).hostname or ""
        return validate_outbound_url(f"{base}{path}", allow_hosts={host})

    def probe(self) -> dict:
        return self._request("GET", "/api/tags")

    def complete(self, prompt: str) -> str:
        if not self.gate.acquire(timeout=self.wait):
            raise AppError("provider_busy", "The local model is already in use.", 429)
        try:
            body = self._request(
                "POST",
                "/api/generate",
                json={"model": self.settings.ollama_model or "llama3.2", "prompt": prompt[:4000], "stream": False},
            )
        finally:
            self.gate.release()
        text = body.get("response") if isinstance(body, dict) else None
        if not text:
            raise AppError("provider_failed", "The local model returned no text.", 502)
        return str(text)

    def _request(self, method: str, path: str, json: dict | None = None) -> dict:
        url = self._url(path)
        try:
            if method == "GET":
                response = self.client.get(url)
            else:
                response = self.client.post(url, json=json)
        except httpx.TimeoutException as exc:
            raise AppError("provider_timeout", "The local model did not answer in time.", 504) from exc
        except httpx.HTTPError as exc:
            raise AppError("provider_failed", "The local model could not be reached.", 502) from exc
        if response.status_code >= 400:
            raise AppError("provider_failed", "The local model rejected the request.", 502)
        try:
            return response.json()
        except Exception as exc:
            raise AppError("provider_failed", "The local model returned an unreadable response.", 502) from exc


class PruneModelProvider:
    name = "prune"

    def __init__(self, settings: Settings, client=None) -> None:
        self.settings = settings
        self.client = client

    def complete(self, prompt: str) -> str:
        del prompt
        if not self.settings.prune_enabled:
            raise AppError("prune_disabled", "Prune is off, and the hub will not switch to another paid model.", 409)
        if not self.settings.prune_api_key:
            raise AppError("prune_unconfigured", "Prune has no key. No other provider was used.", 409)
        if self.client is None:
            raise AppError("prune_failed", "Prune did not answer. No other provider was used.", 502)
        try:
            response = self.client.post(
                self.settings.prune_base_url.rstrip("/") + "/chat/completions",
                headers={"Authorization": "Bearer " + self.settings.prune_api_key},
                json={"model": self.settings.prune_model or "default", "messages": []},
            )
        except Exception as exc:
            raise AppError("prune_failed", "Prune did not answer. No other provider was used.", 502) from exc
        if getattr(response, "status_code", 500) >= 400:
            raise AppError("prune_failed", "Prune rejected the request. No other provider was used.", 502)
        return "Prune response"


def resolve_model(settings: Settings, client=None, gate=None):
    if settings.llm_provider == "prune":
        return PruneModelProvider(settings, client=client)
    if settings.llm_provider == "ollama":
        return OllamaModelProvider(settings, client=client, gate=gate)
    if settings.llm_provider != "mock":
        raise AppError("provider_unknown", "That model provider is not available.", 400)
    return MockModelProvider()
