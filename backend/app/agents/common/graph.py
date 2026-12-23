"""Compatibility re-export: the shared workflow lives in agentcore."""

from agentcore.graph import AgentOutput, AgentState, ContextLoader, build_graph
from agentcore.spec import AgentSpec

from app.agents.common.rules import PERSIAN_OUTPUT_RULES as OUTPUT_RULES

__all__ = ["OUTPUT_RULES", "AgentOutput", "AgentSpec", "AgentState", "ContextLoader", "build_graph"]
