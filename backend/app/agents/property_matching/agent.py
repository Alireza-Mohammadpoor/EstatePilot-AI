"""Property matching agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from app.agents.common.graph import AgentSpec

SPEC = AgentSpec(
    name="property_matching",
    instructions="You explain which available properties fit the customer's requirements.",
    tools=("search_properties",),
)
