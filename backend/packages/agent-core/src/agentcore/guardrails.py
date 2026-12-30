"""Decides whether a model reply may be shown or must go to a human."""

import json
import math
import logging
import unicodedata
from collections.abc import Callable
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, StrictStr, field_validator

logger = logging.getLogger("agentcore")


class AgentOutput(BaseModel):
    """The minimum shape of a reply that may be shown. Extra keys are ignored unless a subclass declares them."""

    answer: StrictStr
    confidence: float = Field(ge=0, le=1, allow_inf_nan=False)

    @field_validator("answer")
    @classmethod
    def answer_not_blank(cls, value: str) -> str:
        categories = [unicodedata.category(char) for char in value]
        if "Cs" in categories:  # lone surrogate: the text cannot be encoded as UTF-8
            raise ValueError("answer is not valid Unicode")
        # Separators (Z*) and control/format characters (C*) alone would display as nothing.
        if all(category[0] in "CZ" for category in categories):
            raise ValueError("answer is blank")
        return value

    @field_validator("confidence", mode="before")
    @classmethod
    def confidence_is_a_number(cls, value: Any) -> Any:
        if isinstance(value, bool | bytes | bytearray):
            raise ValueError("confidence must be a number")

        if isinstance(value, str):
            try:
                value = float(value.strip())
            except (ValueError, OverflowError):
                raise ValueError("confidence must be a valid number") from None

        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("confidence must be finite")

        return value


class EscalationReason(StrEnum):
    INVALID_OUTPUT = "invalid_output"
    LOW_CONFIDENCE = "low_confidence"
    CHECK_FAILED = "check_failed"  # an application check rejected a well-formed reply
    APPROVAL_REQUIRED = "approval_required"  # the agent's replies are always reviewed
    HUMAN_CONTROL = "human_control"  # a person has taken over


# (validated reply, context) -> True if the reply may be shown.
OutputCheck = Callable[[AgentOutput, list[Any]], bool]


def passes_checks(output: AgentOutput, context: list[Any], checks: tuple[OutputCheck, ...]) -> bool:
    """Fail closed: a check that raises or returns anything but True rejects the reply."""
    for check in checks:
        try:
            if check(output, list(context)) is not True:
                return False
        except Exception as exc:
            logger.warning("Output check failed: %s", type(exc).__name__)
            return False
    return True


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate key")
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"{value} is not valid JSON")


def parse_output(content: str, model: type[AgentOutput] = AgentOutput) -> AgentOutput | None:
    """Return the validated reply, or None if it is not usable.

    Only strict JSON is accepted: NaN, Infinity and duplicate keys make a reply unusable.
    """
    try:
        data = json.loads(content, object_pairs_hook=_unique_keys, parse_constant=_reject_constant)
        return model.model_validate(data)
    except (ValueError, TypeError, RecursionError):
        return None


def escalation_reason(output: AgentOutput | None, min_confidence: float) -> EscalationReason | None:
    """Return why a reply needs a human, or None if it may be shown. Anything doubtful escalates."""
    if not 0 <= min_confidence <= 1:  # also rejects NaN, which would otherwise let every reply through
        raise ValueError("min_confidence must be between 0 and 1")
    if output is None:
        return EscalationReason.INVALID_OUTPUT
    try:
        in_range = 0 <= output.confidence <= 1
    except TypeError:  # a subclass may have loosened the field
        in_range = False
    if not in_range:
        return EscalationReason.INVALID_OUTPUT
    if output.confidence < min_confidence:
        return EscalationReason.LOW_CONFIDENCE
    return None
