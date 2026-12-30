import asyncio
import math
from collections.abc import Awaitable, Callable
from dataclasses import replace
from typing import Any

from agentcore.context import RunContext, RunContextLoader
from agentcore.errors import RunTimeoutError
from agentcore.events import AgentEvent, Observer, emit
from agentcore.graph import AgentState, build_graph
from agentcore.guardrails import EscalationReason
from agentcore.llm import LLMProvider
from agentcore.result import AgentResult, Escalation, RunStatus
from agentcore.spec import AgentSpec
from agentcore.tools import ToolCallRecord, ToolRegistry

# Returns True while a person, not the agent, is handling this case.
HumanControlCheck = Callable[[], Awaitable[bool]]


def _handed_over(result: AgentResult) -> AgentResult:
    """Withhold the reply because a person took over. The draft is kept for them."""
    return replace(
        result,
        status=RunStatus.NEEDS_HUMAN,
        answer=None,
        escalation=Escalation(EscalationReason.HUMAN_CONTROL, result.draft_answer, result.confidence),
    )


async def _no_context(_: RunContext) -> list[Any]:
    return []


class AgentRunner:
    def __init__(self, llm: LLMProvider, *, registry: ToolRegistry | None = None, observer: Observer | None = None):
        self._llm = llm
        self._registry = registry if registry is not None else ToolRegistry()
        self._observer = observer

    async def run(
        self,
        spec: AgentSpec,
        input: dict[str, Any],
        *,
        load_context: RunContextLoader = _no_context,
        deps: Any = None,
        run_id: str | None = None,
        timeout: float | None = None,
        human_in_control: HumanControlCheck | None = None,
    ) -> AgentResult:
        """timeout limits the whole run in seconds.

        human_in_control is asked before the model is called and again before an answer is released,
        so a takeover during generation still suppresses the reply. An error from it fails the run.
        """
        if timeout is not None and not (math.isfinite(timeout) and timeout > 0):
            raise ValueError("timeout must be a positive, finite number of seconds")

        def event(kind: str, **details: Any) -> None:
            emit(self._observer, AgentEvent(kind, spec.name, run_id, **details))

        event("run_started")
        try:
            for name in spec.tools:  # fail before any LLM call on a missing or side-effecting tool
                self._registry.authorize(spec.tools, name)
            executor = self._registry.executor(
                spec.tools, deps, observer=self._observer, agent=spec.name, run_id=run_id
            )
            context = RunContext(input, executor, deps, run_id)

            async def gather(_: dict[str, Any]) -> list[Any]:
                return await load_context(context)

            limit = asyncio.timeout(timeout)
            try:
                async with limit:
                    if human_in_control is not None and await human_in_control():
                        result = _withheld(tuple(executor.records))
                    else:
                        state = await build_graph(spec, self._llm, gather).ainvoke({"input": input})
                        result = _to_result(state, tuple(executor.records))
                        if human_in_control is not None and await human_in_control():
                            result = _handed_over(result)
            except TimeoutError as exc:
                if not limit.expired():
                    raise  # a timeout from a provider or loader, not this run's deadline
                raise RunTimeoutError(f"Agent run timed out: {spec.name}") from exc
        except BaseException as exc:  # includes cancellation, so every started run also ends
            event("run_failed", error=type(exc).__name__)
            raise
        event("run_finished", status=result.status, reason=result.escalation.reason if result.escalation else None)
        return result


def _withheld(tool_calls: tuple[ToolCallRecord, ...]) -> AgentResult:
    """The model was not called at all."""
    return AgentResult(
        status=RunStatus.NEEDS_HUMAN,
        confidence=0.0,
        model=None,
        escalation=Escalation(EscalationReason.HUMAN_CONTROL, "", 0.0),
        tool_calls=tool_calls,
    )


def _to_result(state: AgentState, tool_calls: tuple[ToolCallRecord, ...]) -> AgentResult:
    reason = state["escalation_reason"]
    return AgentResult(
        status=RunStatus.NEEDS_HUMAN if reason else RunStatus.ANSWERED,
        confidence=state["confidence"],
        model=state["model"],
        answer=None if reason else state["answer"],
        output=state["output"],
        escalation=Escalation(reason, state["answer"], state["confidence"]) if reason else None,
        tokens_in=state["tokens_in"],
        tokens_out=state["tokens_out"],
        tool_calls=tool_calls,
    )
