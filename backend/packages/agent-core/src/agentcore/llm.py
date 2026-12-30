from dataclasses import dataclass
from typing import Protocol

from agentcore.errors import ProviderNotConfigured


@dataclass(frozen=True)
class ChatMessage:
    role: str  # system | user | assistant
    content: str


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model: str
    tokens_in: int | None = None
    tokens_out: int | None = None


class LLMProvider(Protocol):
    async def generate(self, messages: list[ChatMessage], *, json_mode: bool = False) -> LLMResponse: ...


class UnconfiguredLLM:
    """Stands in when no provider is configured: builds fine, fails when used."""

    def __init__(self, message: str = "No LLM provider configured"):
        self._message = message

    async def generate(self, messages: list[ChatMessage], *, json_mode: bool = False) -> LLMResponse:
        raise ProviderNotConfigured(self._message)
