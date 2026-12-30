"""Bounded retries and timeouts for provider calls.

Only failures marked retryable are repeated. Cancellation is never caught.
"""

import asyncio
import logging
import math
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from agentcore.errors import ProviderError, ProviderTimeoutError
from agentcore.llm import ChatMessage, LLMProvider, LLMResponse

logger = logging.getLogger("agentcore")


@dataclass(frozen=True)
class RetryPolicy:
    max_attempts: int = 3
    base_delay: float = 0.5  # seconds; doubles after each failed attempt
    max_delay: float = 8.0
    attempt_timeout: float | None = 60.0  # limits one whole attempt, not each network step

    def __post_init__(self) -> None:
        if not isinstance(self.max_attempts, int) or self.max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        if not (0 <= self.base_delay <= self.max_delay and math.isfinite(self.max_delay)):
            raise ValueError("require 0 <= base_delay <= max_delay")
        if self.attempt_timeout is not None and not (
            math.isfinite(self.attempt_timeout) and self.attempt_timeout > 0
        ):
            raise ValueError("attempt_timeout must be a positive, finite number of seconds")

    def delay(self, attempt: int) -> float:
        """Jittered exponential backoff, so parallel callers do not retry in step."""
        ceiling = min(self.max_delay, self.base_delay * 2 ** (attempt - 1))
        return ceiling * random.uniform(0.5, 1.0)


async def with_retry[T](
    call: Callable[[], Awaitable[T]],
    policy: RetryPolicy,
    *,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
) -> T:
    """Run call() under the policy. Only use it for requests that are safe to repeat."""
    attempt = 1
    while True:
        limit = asyncio.timeout(policy.attempt_timeout)
        try:
            try:
                async with limit:
                    return await call()
            except TimeoutError as exc:
                if not limit.expired():
                    raise
                raise ProviderTimeoutError() from exc
        except ProviderError as exc:
            if not exc.retryable or attempt >= policy.max_attempts:
                raise
            logger.warning("Provider attempt %d failed: %s", attempt, type(exc).__name__)
        await sleep(policy.delay(attempt))
        attempt += 1


class RetryingLLM:
    """An LLMProvider that applies a RetryPolicy to another provider."""

    def __init__(
        self,
        provider: LLMProvider,
        policy: RetryPolicy | None = None,
        *,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.provider, self.policy, self._sleep = provider, policy or RetryPolicy(), sleep

    async def generate(self, messages: list[ChatMessage], *, json_mode: bool = False) -> LLMResponse:
        return await with_retry(
            lambda: self.provider.generate(messages, json_mode=json_mode), self.policy, sleep=self._sleep
        )
