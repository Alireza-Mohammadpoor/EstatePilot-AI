"""Property matching agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from agentcore.spec import AgentSpec

from app.agents.common.rules import PERSIAN_OUTPUT_RULES

SPEC = AgentSpec(
    name="property_matching",
    instructions="You explain which available properties fit the customer's requirements.",
    tools=("search_properties",),
    output_rules=PERSIAN_OUTPUT_RULES,
)
