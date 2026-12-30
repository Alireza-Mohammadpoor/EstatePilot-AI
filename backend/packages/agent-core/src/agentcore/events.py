"""Execution events. They carry metadata only: never arguments, results, prompts or replies."""

import logging
from dataclasses import dataclass
from typing import Protocol

logger = logging.getLogger("agentcore")


@dataclass(frozen=True)
class AgentEvent:
    type: str  # run_started | run_finished | run_failed | tool_finished
    agent: str | None = None
    run_id: str | None = None
    tool: str | None = None
    status: str | None = None
    duration_ms: int | None = None
    error: str | None = None  # exception class name, never its message
    reason: str | None = None  # why a finished run needs a person


class Observer(Protocol):
    def on_event(self, event: AgentEvent) -> None: ...


class LoggingObserver:
    def on_event(self, event: AgentEvent) -> None:
        logger.info("%s", event)


def emit(observer: Observer | None, event: AgentEvent) -> None:
    """Deliver an event. A broken observer must never break a run."""
    if observer is None:
        return
    try:
        observer.on_event(event)
    except Exception as exc:
        logger.warning("Observer failed: %s", type(exc).__name__)
