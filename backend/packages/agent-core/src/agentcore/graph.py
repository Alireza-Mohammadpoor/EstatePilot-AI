"""Shared LangGraph workflow: gather context -> generate -> guardrail -> answer OR ask a human."""

import json
from collections.abc import Awaitable, Callable
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from agentcore.guardrails import AgentOutput, EscalationReason, escalation_reason, parse_output, passes_checks
from agentcore.llm import ChatMessage, LLMProvider
from agentcore.spec import AgentSpec

ContextLoader = Callable[[dict[str, Any]], Awaitable[list[Any]]]


class AgentState(TypedDict, total=False):
    input: dict[str, Any]
    context: list[Any]
    answer: str
    confidence: float
    needs_human: bool
    model: str
    output: AgentOutput | None
    escalation_reason: EscalationReason | None
    tokens_in: int | None
    tokens_out: int | None


def _json_default(value: Any) -> Any:
    """Serialize context values JSON does not know.

    Pydantic models are dumped, not str()-ed: str() would include fields declared with exclude=True.
    """
    if isinstance(value, BaseModel):
        try:
            return value.model_dump(mode="json")
        except ValueError:  # a field type with no JSON form; json.dumps handles the leftovers
            return value.model_dump()
    return str(value)


def build_graph(spec: AgentSpec, llm: LLMProvider, load_context: ContextLoader) -> CompiledStateGraph:
    async def gather(state: AgentState) -> AgentState:
        return {"context": await load_context(state["input"])}

    async def generate(state: AgentState) -> AgentState:
        payload = json.dumps(
            {"input": state["input"], "context": state["context"]}, ensure_ascii=False, default=_json_default
        )
        response = await llm.generate(
            [ChatMessage("system", f"{spec.instructions}\n{spec.output_rules}"), ChatMessage("user", payload)],
            json_mode=True,
        )
        output = parse_output(response.content, spec.output_model)
        reason = escalation_reason(output, spec.min_confidence)
        if reason is EscalationReason.INVALID_OUTPUT:
            output = None
        elif reason is None and not passes_checks(output, state["context"], spec.checks):
            reason = EscalationReason.CHECK_FAILED
        if reason is None and spec.require_approval:
            reason = EscalationReason.APPROVAL_REQUIRED
        return {
            "output": output,
            # Invalid output is never shown to a client.
            "answer": output.answer if output else "",
            "confidence": output.confidence if output else 0.0,
            "escalation_reason": reason,
            "model": response.model,
            "tokens_in": response.tokens_in,
            "tokens_out": response.tokens_out,
        }

    def guardrail(state: AgentState) -> str:
        return "ask_human" if state["escalation_reason"] else "respond"

    async def respond(_: AgentState) -> AgentState:
        return {"needs_human": False}

    async def ask_human(_: AgentState) -> AgentState:
        return {"needs_human": True}

    graph = StateGraph(AgentState)
    graph.add_node("gather", gather)
    graph.add_node("generate", generate)
    graph.add_node("respond", respond)
    graph.add_node("ask_human", ask_human)
    graph.add_edge(START, "gather")
    graph.add_edge("gather", "generate")
    graph.add_conditional_edges("generate", guardrail, ["respond", "ask_human"])
    graph.add_edge("respond", END)
    graph.add_edge("ask_human", END)
    return graph.compile()
