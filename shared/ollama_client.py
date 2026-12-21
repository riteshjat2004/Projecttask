"""Lightweight stdlib-only client for local Ollama chat, tool calling, and embeddings."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from .config import LLMConfig


class OllamaError(RuntimeError):
    """Raised when Ollama is unreachable or returns an unexpected payload."""


class OllamaClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        embedding_model: str | None = None,
        timeout: float = 120.0,
    ) -> None:
        cfg = LLMConfig.from_env()
        self.base_url = (base_url or cfg.ollama_base_url).rstrip("/")
        self.model = model or cfg.ollama_model
        self.embedding_model = embedding_model or cfg.ollama_embedding_model
        self.timeout = timeout

    def _request_json(self, path: str, payload: dict[str, Any] | None = None, timeout: float | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json"} if data is not None else {}
        req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise OllamaError(f"Ollama HTTP {exc.code} on {path}: {body[:300]}") from exc
        except urllib.error.URLError as exc:
            raise OllamaError(f"Could not reach Ollama at {self.base_url}: {exc.reason}") from exc

    def is_available(self, timeout: float = 2.0) -> bool:
        try:
            self._request_json("/api/tags", timeout=timeout)
            return True
        except OllamaError:
            return False

    def list_models(self) -> list[str]:
        data = self._request_json("/api/tags", timeout=5.0)
        return [m.get("name", "") for m in data.get("models", []) if m.get("name")]

    def chat(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.2,
        model: str | None = None,
    ) -> dict[str, Any]:
        """Call Ollama /api/chat and return the raw message dict (content + optional tool_calls)."""
        payload: dict[str, Any] = {
            "model": model or self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature},
        }
        if tools:
            payload["tools"] = [
                {"type": "function", "function": t} if "type" not in t else t for t in tools
            ]
        resp = self._request_json("/api/chat", payload)
        message = resp.get("message")
        if not isinstance(message, dict):
            raise OllamaError(f"Unexpected /api/chat response: {resp}")
        return message

    def embed(self, texts: list[str], *, model: str | None = None) -> list[list[float]]:
        """Generate dense vector embeddings using Ollama /api/embed."""
        if not texts:
            return []
        target_model = model or self.embedding_model
        resp = self._request_json(
            "/api/embed",
            {"model": target_model, "input": texts},
        )
        embeddings = resp.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise OllamaError(f"Unexpected /api/embed response for {len(texts)} inputs")
        return embeddings
