"""Test doubles for applications built on agentcore."""

import json

from agentcore.llm import ChatMessage, LLMResponse


class FakeLLM:
    def __init__(self, content: str | None = None, *, error: Exception | None = None):
        self.content = content if content is not None else json.dumps({"answer": "ok", "confidence": 0.9})
        self.error = error
        self.calls: list[list[ChatMessage]] = []

    async def generate(self, messages: list[ChatMessage], *, json_mode: bool = False) -> LLMResponse:
        self.calls.append(messages)
        if self.error:
            raise self.error
        return LLMResponse(self.content, "fake-model", 10, 5)
