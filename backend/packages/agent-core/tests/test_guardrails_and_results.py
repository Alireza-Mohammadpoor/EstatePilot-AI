import asyncio
import json

import pytest

from agentcore.errors import ProviderError
from agentcore.guardrails import AgentOutput, EscalationReason, escalation_reason, parse_output
from agentcore.result import RunStatus
from agentcore.runner import AgentRunner
from agentcore.spec import AgentSpec
from agentcore.testing import FakeLLM

SPEC = AgentSpec("demo", "Help.")


def reply(confidence=0.9, answer="yes", **extra):
    return json.dumps({"answer": answer, "confidence": confidence, **extra})


def run(llm, spec=SPEC, **kwargs):
    return asyncio.run(AgentRunner(llm, **kwargs).run(spec, {}))


@pytest.mark.parametrize(
    "content",
    ["", None, "x", "[]", "{}", reply(answer=None), reply(answer=" "), reply(2), reply(True), "[" * 100000],
)
def test_unusable_replies_are_rejected(content):
    assert parse_output(content) is None


@pytest.mark.parametrize(
    "confidence,reason", [(0.6, None), (0.59, EscalationReason.LOW_CONFIDENCE), (1, None)]
)
def test_threshold(confidence, reason):
    assert escalation_reason(parse_output(reply(confidence)), 0.6) == reason


def test_answered_result():
    result = run(FakeLLM(reply()))
    assert (result.status, result.answer, result.draft_answer) == (RunStatus.ANSWERED, "yes", "yes")
    assert (result.escalation, result.tokens_in, result.tokens_out, result.model) == (None, 10, 5, "fake-model")


def test_low_confidence_keeps_the_draft_only_in_the_escalation():
    result = run(FakeLLM(reply(0.1)))
    assert result.needs_human and result.answer is None
    assert result.escalation.reason == EscalationReason.LOW_CONFIDENCE
    assert result.draft_answer == "yes"


def test_invalid_output_escalates_with_an_empty_draft():
    result = run(FakeLLM("nonsense"))
    assert (result.escalation.reason, result.draft_answer, result.confidence) == ("invalid_output", "", 0.0)
    assert result.output is None


def test_a_custom_output_model_adds_required_fields():
    class Scored(AgentOutput):
        score: int

    spec = AgentSpec("demo", "Help.", output_model=Scored)
    assert run(FakeLLM(reply(score=3)), spec).output.score == 3
    assert run(FakeLLM(reply()), spec).escalation.reason == EscalationReason.INVALID_OUTPUT


@pytest.mark.parametrize("error,last", [(None, "run_finished"), (ProviderError("private"), "run_failed")])
def test_run_events(error, last):
    events = []

    class Observer:
        def on_event(self, event):
            events.append(event)

    try:
        run(FakeLLM(error=error), observer=Observer())
    except ProviderError:
        pass
    assert [e.type for e in events] == ["run_started", last]
    assert "private" not in repr(events)
