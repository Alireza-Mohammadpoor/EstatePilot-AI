"""Follow-up agent. Scaffold: uses the shared graph; domain-specific nodes are still to be built."""

from agentcore.spec import AgentSpec

from app.agents.common.rules import PERSIAN_OUTPUT_RULES

SPEC = AgentSpec(
    name="follow_up",
    instructions="You draft a short follow-up message for an employee to review. Never send it yourself.",
    tools=(),
    output_rules=PERSIAN_OUTPUT_RULES,
)
