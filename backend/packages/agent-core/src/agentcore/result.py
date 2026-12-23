"""What a run returns. The application owns the human review queue; the core only says what needs review."""

from dataclasses import dataclass
from enum import StrEnum

from agentcore.guardrails import AgentOutput, EscalationReason
from agentcore.tools import ToolCallRecord


class RunStatus(StrEnum):
    ANSWERED = "answered"
    NEEDS_HUMAN = "needs_human"


@dataclass(frozen=True)
class Escalation:
    reason: EscalationReason
    draft_answer: str  # for the reviewer only; empty when the reply was invalid
    confidence: float


@dataclass(frozen=True)
class AgentResult:
    status: RunStatus
    confidence: float
    model: str | None
    answer: str | None = None  # None unless the answer may be shown
    output: AgentOutput | None = None
    escalation: Escalation | None = None
    tokens_in: int | None = None
    tokens_out: int | None = None
    tool_calls: tuple[ToolCallRecord, ...] = ()

    @property
    def needs_human(self) -> bool:
        return self.status is RunStatus.NEEDS_HUMAN

    @property
    def draft_answer(self) -> str:
        return self.escalation.draft_answer if self.escalation else self.answer
