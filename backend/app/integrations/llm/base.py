from dataclasses import dataclass
from typing import Any, Protocol


class ProviderNotConfigured(RuntimeError):
    """Raised when an AI feature is used without a configured provider."""


class ProviderError(RuntimeError):
    pass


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
    async def generate(self, messages: list[ChatMessage], *, json_mode: bool = False) -> Any:
        raise ProviderNotConfigured("No LLM provider configured (set LLM_PROVIDER)")
