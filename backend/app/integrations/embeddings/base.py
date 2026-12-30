"""Embedding provider abstraction + an OpenAI-style /embeddings adapter (untested against a live API)."""

from typing import Protocol

import httpx
from agentcore.errors import ProviderError, ProviderNotConfigured
from agentcore.retry import RetryPolicy, with_retry

from app.core.config import get_settings


class EmbeddingProvider(Protocol):
    model: str

    async def embed(self, texts: list[str]) -> list[list[float]]: ...


# Two attempts must finish inside the search_knowledge tool timeout (65 s).
_RETRY = RetryPolicy(max_attempts=2, attempt_timeout=30)


class OpenAICompatibleEmbeddings:
    def __init__(self, base_url: str, api_key: str, model: str, dim: int):
        self.model = model
        self._dim = dim
        self._url = base_url.rstrip("/") + "/embeddings"
        self._headers = {"Authorization": f"Bearer {api_key}"}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        return await with_retry(lambda: self._embed_once(texts), _RETRY)

    async def _embed_once(self, texts: list[str]) -> list[list[float]]:
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    self._url, json={"model": self.model, "input": texts}, headers=self._headers
                )
                response.raise_for_status()
            data = sorted(response.json()["data"], key=lambda d: d["index"])
            vectors = [d["embedding"] for d in data]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            code = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
            transient = isinstance(exc, httpx.TransportError) or (code is not None and (code == 429 or code >= 500))
            raise ProviderError(f"Embedding request failed: {type(exc).__name__}", retryable=transient) from exc
        if len(vectors) != len(texts) or any(len(v) != self._dim for v in vectors):
            raise ProviderError(f"Provider did not return {len(texts)} vectors of dimension {self._dim}")
        return vectors


def get_embedding_provider() -> EmbeddingProvider:
    s = get_settings()
    if s.embedding_provider == "none":
        raise ProviderNotConfigured("No embedding provider configured (set EMBEDDING_PROVIDER)")
    if not (s.embedding_base_url and s.embedding_api_key and s.embedding_model):
        raise ProviderNotConfigured("EMBEDDING_BASE_URL, EMBEDDING_API_KEY and EMBEDDING_MODEL are required")
    return OpenAICompatibleEmbeddings(
        s.embedding_base_url, s.embedding_api_key.get_secret_value(), s.embedding_model, s.embedding_dim
    )
