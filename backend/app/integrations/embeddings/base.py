"""Embedding provider abstraction + an OpenAI-style /embeddings adapter (untested against a live API)."""

from typing import Protocol

import httpx

from app.core.config import get_settings
from app.integrations.llm.base import ProviderError, ProviderNotConfigured


class EmbeddingProvider(Protocol):
    model: str

    async def embed(self, texts: list[str]) -> list[list[float]]: ...


class OpenAICompatibleEmbeddings:
    def __init__(self, base_url: str, api_key: str, model: str, dim: int):
        self.model = model
        self._dim = dim
        self._url = base_url.rstrip("/") + "/embeddings"
        self._headers = {"Authorization": f"Bearer {api_key}"}

    async def embed(self, texts: list[str]) -> list[list[float]]:
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    self._url, json={"model": self.model, "input": texts}, headers=self._headers
                )
                response.raise_for_status()
            data = sorted(response.json()["data"], key=lambda d: d["index"])
            vectors = [d["embedding"] for d in data]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise ProviderError(f"Embedding request failed: {type(exc).__name__}") from exc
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
