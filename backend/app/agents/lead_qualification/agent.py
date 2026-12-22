"""Lead qualification agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from app.agents.common.graph import AgentSpec

SPEC = AgentSpec(
    name="lead_qualification",
    instructions="You assess a real estate lead's intent, budget, area and urgency, and list missing information.",
    tools=(),
)
