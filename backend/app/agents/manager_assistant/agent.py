"""Manager assistant agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from app.agents.common.graph import AgentSpec

SPEC = AgentSpec(
    name="manager_assistant",
    instructions="You help the agency manager understand internal procedures and operations.",
    tools=("search_knowledge",),
)
