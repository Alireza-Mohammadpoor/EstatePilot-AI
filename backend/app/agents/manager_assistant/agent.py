"""Manager assistant agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from agentcore.spec import AgentSpec

from app.agents.common.rules import PERSIAN_OUTPUT_RULES

SPEC = AgentSpec(
    name="manager_assistant",
    instructions="You help the agency manager understand internal procedures and operations.",
    tools=("search_knowledge",),
    output_rules=PERSIAN_OUTPUT_RULES,
)
