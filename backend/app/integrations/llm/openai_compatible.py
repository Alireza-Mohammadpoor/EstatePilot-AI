"""Adapter for any server exposing the OpenAI-style /chat/completions API.
Not verified against a live provider in this scaffold."""

import httpx

from app.integrations.llm.base import ChatMessage, LLMResponse, ProviderError


class OpenAICompatibleLLM:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 60):
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}"}
        self._model = model
        self._timeout = timeout

    async def generate(self, messages: list[ChatMessage], *, json_mode: bool = False) -> LLMResponse:
        body: dict = {"model": self._model, "messages": [vars(m) for m in messages]}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        try:
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.post(self._url, json=body, headers=self._headers)
                response.raise_for_status()
                data = response.json()
            usage = data.get("usage") or {}
            return LLMResponse(
                content=data["choices"][0]["message"]["content"] or "",
                model=self._model,
                tokens_in=usage.get("prompt_tokens"),
                tokens_out=usage.get("completion_tokens"),
            )
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            raise ProviderError(f"LLM request failed: {type(exc).__name__}") from exc
