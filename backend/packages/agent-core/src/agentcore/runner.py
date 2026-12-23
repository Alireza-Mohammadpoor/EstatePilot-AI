from typing import Any

from agentcore.context import RunContext, RunContextLoader
from agentcore.events import AgentEvent, Observer, emit
from agentcore.graph import AgentState, build_graph
from agentcore.llm import LLMProvider
from agentcore.result import AgentResult, Escalation, RunStatus
from agentcore.spec import AgentSpec
from agentcore.tools import ToolCallRecord, ToolRegistry


async def _no_context(_: RunContext) -> list[Any]:
    return []


class AgentRunner:
    def __init__(self, llm: LLMProvider, *, registry: ToolRegistry | None = None, observer: Observer | None = None):
        self._llm = llm
        self._registry = registry or ToolRegistry()
        self._observer = observer

    async def run(
        self,
        spec: AgentSpec,
        input: dict[str, Any],
        *,
        load_context: RunContextLoader = _no_context,
        deps: Any = None,
        run_id: str | None = None,
    ) -> AgentResult:
        for name in spec.tools:  # fail before any LLM call on a missing or side-effecting tool
            self._registry.authorize(spec.tools, name)
        executor = self._registry.executor(
            spec.tools, deps, observer=self._observer, agent=spec.name, run_id=run_id
        )
        context = RunContext(input, executor, deps, run_id)

        async def gather(_: dict[str, Any]) -> list[Any]:
            return await load_context(context)

        def event(kind: str, **details: Any) -> None:
            emit(self._observer, AgentEvent(kind, spec.name, run_id, **details))

        event("run_started")
        try:
            state = await build_graph(spec, self._llm, gather).ainvoke({"input": input})
        except Exception as exc:
            event("run_failed", error=type(exc).__name__)
            raise
        result = _to_result(state, tuple(executor.records))
        event("run_finished", status=result.status)
        return result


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
