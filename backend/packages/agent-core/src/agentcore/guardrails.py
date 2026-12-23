"""Decides whether a model reply may be shown or must go to a human."""

import json
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, StrictStr, field_validator


class AgentOutput(BaseModel):
    """The minimum shape of a reply that may be shown. Extra keys are ignored unless a subclass declares them."""

    answer: StrictStr
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)

    @field_validator("answer")
    @classmethod
    def answer_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("answer is blank")
        return value

    @field_validator("confidence", mode="before")
    @classmethod
    def confidence_not_boolean(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("confidence must be a number")
        return value


class EscalationReason(StrEnum):
    INVALID_OUTPUT = "invalid_output"
    LOW_CONFIDENCE = "low_confidence"


def parse_output(content: str, model: type[AgentOutput] = AgentOutput) -> AgentOutput | None:
    """Return the validated reply, or None if it is not usable."""
    try:
        return model.model_validate(json.loads(content))
    except (ValueError, TypeError, RecursionError):
        return None


def escalation_reason(output: AgentOutput | None, min_confidence: float) -> EscalationReason | None:
    if output is None:
        return EscalationReason.INVALID_OUTPUT
    if output.confidence < min_confidence:
        return EscalationReason.LOW_CONFIDENCE
    return None
