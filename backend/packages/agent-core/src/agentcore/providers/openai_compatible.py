"""Adapter for any server exposing the OpenAI-style /chat/completions API.
Not verified against a live provider."""

from typing import Any

import httpx

from agentcore.errors import ProviderError
from agentcore.llm import ChatMessage, LLMResponse


class OpenAICompatibleLLM:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 60):
        """timeout is passed to httpx: it limits each connect/read/write step, not the whole request."""
        if not isinstance(api_key, str):
            raise TypeError("api_key must be a string")
        api_key = api_key.strip()  # secrets read from files often end with a newline
        if not (api_key.isascii() and api_key.isprintable()):
            # Reject here: httpx's own error message would contain the key. Never include it.
            raise ValueError("api_key contains characters that cannot be sent in an HTTP header")
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._model = model
        self._timeout = timeout

    async def generate(self, messages: list[ChatMessage], *, json_mode: bool = False) -> LLMResponse:
        body: dict[str, Any] = {
            "model": self._model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(self._url, json=body, headers=self._headers)
                response.raise_for_status()
                data = response.json()
            content = data["choices"][0]["message"]["content"]
            if content is None:  # e.g. a refusal: the guardrail escalates an empty reply
                content = ""
            if not isinstance(content, str):
                raise TypeError("content is not a string")
            usage = data.get("usage")
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            raise ProviderError(
                f"LLM request failed: HTTPStatusError {code}", retryable=code in (408, 429) or code >= 500
            ) from exc
        except (httpx.HTTPError, httpx.InvalidURL, KeyError, IndexError, TypeError, ValueError, RecursionError) as exc:
            transient = isinstance(exc, httpx.TransportError) and not isinstance(exc, httpx.UnsupportedProtocol)
            raise ProviderError(f"LLM request failed: {type(exc).__name__}", retryable=transient) from exc
        if not isinstance(usage, dict):
            usage = {}
        return LLMResponse(
            content=content,
            model=self._model,
            tokens_in=_token_count(usage.get("prompt_tokens")),
            tokens_out=_token_count(usage.get("completion_tokens")),
        )


def _token_count(value: Any) -> int | None:
    return value if isinstance(value, int) else None
