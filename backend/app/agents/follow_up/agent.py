"""Follow-up agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from app.agents.common.graph import AgentSpec

SPEC = AgentSpec(
    name="follow_up",
    instructions="You draft a short follow-up message for an employee to review. Never send it yourself.",
    tools=(),
)
