from typing import Any

from agentcore.graph import AgentState, ContextLoader, build_graph
from agentcore.llm import LLMProvider
from agentcore.spec import AgentSpec


async def _no_context(_: dict[str, Any]) -> list[Any]:
    return []


class AgentRunner:
    def __init__(self, llm: LLMProvider):
        self._llm = llm

    async def run(
        self, spec: AgentSpec, input: dict[str, Any], *, load_context: ContextLoader = _no_context
    ) -> AgentState:
        return await build_graph(spec, self._llm, load_context).ainvoke({"input": input})
