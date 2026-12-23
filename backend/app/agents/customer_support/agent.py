"""Customer support agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from agentcore.spec import AgentSpec

from app.agents.common.rules import PERSIAN_OUTPUT_RULES

SPEC = AgentSpec(
    name="customer_support",
    instructions="You answer agency customers' questions about procedures and listings politely.",
    tools=("search_knowledge", "search_properties"),
    output_rules=PERSIAN_OUTPUT_RULES,
)
