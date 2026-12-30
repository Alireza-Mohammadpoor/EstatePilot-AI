"""Retries, timeouts, application checks, approval and human takeover."""

import asyncio
import json

import httpx
import pytest

from agentcore.errors import ProviderError, ProviderNotConfigured, ProviderTimeoutError, RunTimeoutError
from agentcore.guardrails import EscalationReason
from agentcore.llm import ChatMessage, LLMResponse
from agentcore.providers.openai_compatible import OpenAICompatibleLLM
from agentcore.retry import RetryingLLM, RetryPolicy
from agentcore.runner import AgentRunner
from agentcore.spec import AgentSpec
from agentcore.testing import FakeLLM

SPEC = AgentSpec("a", "i")
MESSAGES = [ChatMessage("user", "q")]


class Scripted:
    def __init__(self, *outcomes):
        self.outcomes, self.calls = list(outcomes), 0

    async def generate(self, messages, *, json_mode=False):
        self.calls += 1
        outcome = self.outcomes.pop(0)
        if outcome == "hang":
            await asyncio.sleep(60)
        if isinstance(outcome, Exception):
            raise outcome
        return LLMResponse(outcome, "m")


async def no_sleep(_):
    return None


def retrying(llm, **policy):
    return RetryingLLM(llm, RetryPolicy(**policy), sleep=no_sleep)


def run(llm, spec=SPEC, **kwargs):
    return asyncio.run(AgentRunner(llm).run(spec, {"message": "q"}, **kwargs))


def test_retryable_failure_is_retried_until_success():
    llm = Scripted(ProviderError("x", retryable=True), "ok")
    assert asyncio.run(retrying(llm).generate(MESSAGES)).content == "ok"
    assert llm.calls == 2


@pytest.mark.parametrize("error", [ProviderError("permanent"), ProviderNotConfigured("missing")])
def test_permanent_failure_is_not_retried(error):
    llm = Scripted(error, "ok")
    with pytest.raises(type(error)):
        asyncio.run(retrying(llm).generate(MESSAGES))
    assert llm.calls == 1


def test_retries_are_bounded():
    llm = Scripted(*[ProviderError("x", retryable=True)] * 5)
    with pytest.raises(ProviderError):
        asyncio.run(retrying(llm, max_attempts=3).generate(MESSAGES))
    assert llm.calls == 3


def test_slow_attempt_times_out_and_is_retried():
    llm = Scripted("hang", "ok")
    assert asyncio.run(retrying(llm, attempt_timeout=0.01).generate(MESSAGES)).content == "ok"
    with pytest.raises(ProviderTimeoutError):
        asyncio.run(retrying(Scripted("hang"), attempt_timeout=0.01, max_attempts=1).generate(MESSAGES))


@pytest.mark.parametrize("status,retryable", [(400, False), (401, False), (429, True), (500, True), (503, True)])
def test_adapter_classifies_http_status(monkeypatch, status, retryable):
    async def post(_, url, **__):
        return httpx.Response(status, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    with pytest.raises(ProviderError) as caught:
        asyncio.run(OpenAICompatibleLLM("https://x.test", "k", "m").generate(MESSAGES))
    assert caught.value.retryable is retryable


def test_run_timeout():
    with pytest.raises(RunTimeoutError):
        run(Scripted("hang"), timeout=0.01)


@pytest.mark.parametrize("bad", [0, -1, float("nan"), float("inf")])
def test_invalid_run_timeout_is_rejected(bad):
    with pytest.raises(ValueError):
        run(FakeLLM(), timeout=bad)


@pytest.mark.parametrize("check", [lambda o, c: False, lambda o, c: None, lambda o, c: 1 / 0])
def test_failing_or_broken_check_escalates(check):
    result = run(FakeLLM(), AgentSpec("a", "i", checks=(check,)))
    assert result.answer is None
    assert (result.escalation.reason, result.draft_answer) == (EscalationReason.CHECK_FAILED, "ok")


def test_check_receives_context_and_can_pass():
    async def load(_):
        return ["fact"]

    spec = AgentSpec("a", "i", checks=(lambda output, context: context == ["fact"],))
    assert run(FakeLLM(), spec, load_context=load).answer == "ok"


def test_approval_required_keeps_the_draft():
    result = run(FakeLLM(), AgentSpec("a", "i", require_approval=True))
    assert result.needs_human and result.answer is None
    assert result.escalation.reason is EscalationReason.APPROVAL_REQUIRED


def test_human_control_skips_the_model():
    async def taken():
        return True

    llm = FakeLLM()
    result = run(llm, human_in_control=taken)
    assert llm.calls == [] and result.needs_human and result.model is None
    assert result.escalation.reason is EscalationReason.HUMAN_CONTROL


def test_takeover_during_generation_withholds_the_answer():
    answers = iter([False, True])

    async def check():
        return next(answers)

    result = run(FakeLLM(json.dumps({"answer": "draft", "confidence": 1})), human_in_control=check)
    assert result.answer is None and result.draft_answer == "draft"


def test_events_report_the_escalation_reason_without_content():
    events = []

    class Observer:
        def on_event(self, event):
            events.append(event)

    llm = FakeLLM(json.dumps({"answer": "secret-draft", "confidence": 0}))
    asyncio.run(AgentRunner(llm, observer=Observer()).run(SPEC, {"message": "private"}))
    assert events[-1].reason == "low_confidence"
    assert "secret-draft" not in repr(events) and "private" not in repr(events)
