"""Lead qualification agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from agentcore.spec import AgentSpec

from app.agents.common.rules import PERSIAN_OUTPUT_RULES

SPEC = AgentSpec(
    name="lead_qualification",
    instructions="You assess a real estate lead's intent, budget, area and urgency, and list missing information.",
    tools=(),
    output_rules=PERSIAN_OUTPUT_RULES,
)
