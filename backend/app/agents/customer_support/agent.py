"""Customer support agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from app.agents.common.graph import AgentSpec

SPEC = AgentSpec(
    name="customer_support",
    instructions="You answer agency customers' questions about procedures and listings politely.",
    tools=("search_knowledge", "search_properties"),
)
