"""Regression tests for defects found in the 0.1.0 audit."""

import asyncio
import json
import time
import traceback

import httpx
import pytest
from pydantic import BaseModel, ConfigDict, Field, field_validator

from agentcore.errors import (
    ProviderError,
    ToolExecutionError,
    ToolInputError,
    ToolNotAllowed,
    ToolTimeoutError,
)
from agentcore.guardrails import AgentOutput, EscalationReason, escalation_reason, parse_output
from agentcore.llm import ChatMessage, LLMResponse
from agentcore.providers.openai_compatible import OpenAICompatibleLLM
from agentcore.result import AgentResult, RunStatus
from agentcore.runner import AgentRunner
from agentcore.spec import AgentSpec
from agentcore.testing import FakeLLM
from agentcore.tools import Capability, Tool, ToolRegistry

SPEC = AgentSpec("demo", "Help.")


class Args(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str = ""


async def ok_handler(args, deps):
    return "ok"


def make_tool(handler=ok_handler, **changes):
    fields = {"name": "search", "args_model": Args, "timeout": 5} | changes
    return Tool(description="", handler=handler, capability=Capability.READ_ONLY, **fields)


def make_executor(handler=ok_handler, **changes):
    registry = ToolRegistry()
    registry.register(make_tool(handler, **changes))
    return registry.executor(("search",))


class Events:
    def __init__(self):
        self.items = []

    def on_event(self, event):
        self.items.append(event)


# --- guardrails ---


@pytest.mark.parametrize(
    "content",
    [
        '{"answer": "a", "confidence": "0.99"}',
        '{"answer": "a", "confidence": 0.1, "confidence": 0.99}',
        '{"answer": "a", "confidence": 1, "extra": NaN}',
        '{"answer": "a", "confidence": 1, "extra": Infinity}',
        '{"answer": "\\u200b", "confidence": 1}',
        '{"answer": " \\u0000\\ufeff ", "confidence": 1}',
        '{"answer": "\\ud800", "confidence": 1}',
    ],
)
def test_ambiguous_or_invisible_replies_are_rejected(content):
    assert parse_output(content) is None


@pytest.mark.parametrize("answer", ["0", "?", "پاسخ", "می\u200cشود", "👍", "line one\nline two"])
def test_visible_unicode_answers_are_accepted(answer):
    assert parse_output(json.dumps({"answer": answer, "confidence": 1})).answer == answer


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -0.1, 1.1, 60])
def test_an_invalid_threshold_never_lets_a_reply_through(value):
    with pytest.raises(ValueError, match="min_confidence"):
        AgentSpec("a", "i", min_confidence=value)
    with pytest.raises(ValueError, match="min_confidence"):
        escalation_reason(AgentOutput(answer="a", confidence=0.01), value)


@pytest.mark.parametrize("value", [float("nan"), 7.0, None])
def test_an_out_of_range_confidence_escalates(value):
    output = AgentOutput.model_construct(answer="a", confidence=value)
    assert escalation_reason(output, 0.6) is EscalationReason.INVALID_OUTPUT


def test_a_subclass_cannot_slip_past_the_confidence_range():
    class Loose(AgentOutput):
        confidence: float

    spec = AgentSpec("a", "i", output_model=Loose)
    result = asyncio.run(AgentRunner(FakeLLM('{"answer": "a", "confidence": 7}')).run(spec, {}))
    assert result.status is RunStatus.NEEDS_HUMAN
    assert (result.output, result.draft_answer, result.confidence) == (None, "", 0.0)


# --- agent spec ---


@pytest.mark.parametrize(
    "changes",
    [{"tools": "search"}, {"min_confidence": True}, {"min_confidence": "0.5"}, {"output_model": BaseModel}],
)
def test_wrong_spec_types_are_rejected(changes):
    with pytest.raises(TypeError):
        AgentSpec("a", "i", **changes)


def test_spec_tools_are_frozen_into_a_tuple():
    names = ["search"]
    spec = AgentSpec("a", "i", tools=names)
    names.append("other")
    assert spec.tools == ("search",)


def test_a_string_allow_list_does_not_match_substrings():
    registry = ToolRegistry()
    registry.register(make_tool(name="sear"))
    with pytest.raises(TypeError):
        registry.authorize("search", "sear")
    with pytest.raises(TypeError):
        registry.executor("sear")


# --- tools ---


@pytest.mark.parametrize("timeout", [None, 0, -1, float("nan"), float("inf"), True])
def test_unbounded_or_meaningless_timeouts_are_rejected(timeout):
    with pytest.raises(ValueError, match="timeout"):
        ToolRegistry().register(make_tool(timeout=timeout))


def test_a_handler_must_be_callable():
    with pytest.raises(ValueError, match="handler"):
        ToolRegistry().register(make_tool(None))


async def swallows_cancellation(args, deps):
    try:
        await asyncio.sleep(5)
    except asyncio.CancelledError:
        return "late"


async def blocks_the_loop(args, deps):
    time.sleep(0.05)
    return "late"


async def turns_cancellation_into_provider_error(args, deps):
    try:
        await asyncio.sleep(5)
    except asyncio.CancelledError:
        raise ProviderError("interrupted") from None


@pytest.mark.parametrize("handler", [swallows_cancellation, blocks_the_loop, turns_cancellation_into_provider_error])
def test_a_late_tool_is_always_a_timeout(handler):
    executor = make_executor(handler, timeout=0.01)
    with pytest.raises(ToolTimeoutError):
        asyncio.run(executor.call("search", {}))
    assert executor.records[0].status == "timeout"


def test_a_cancelled_tool_call_is_recorded_as_cancelled():
    async def slow(args, deps):
        await asyncio.sleep(5)

    executor = make_executor(slow)

    async def scenario():
        task = asyncio.create_task(executor.call("search", {}))
        await asyncio.sleep(0.01)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert executor.records[0].status == "cancelled"


def test_unknown_argument_names_are_not_echoed():
    with pytest.raises(ToolInputError) as error:
        asyncio.run(make_executor().call("search", {"sk-secret": 1}))
    assert "sk-secret" not in str(error.value)
    assert "extra_forbidden" in str(error.value)


def test_a_crashing_argument_validator_does_not_leak_the_value():
    class Crashing(Args):
        @field_validator("query")
        @classmethod
        def crash(cls, value):
            raise KeyError(value)

    executor = make_executor(args_model=Crashing)
    with pytest.raises(ToolInputError) as error:
        asyncio.run(executor.call("search", {"query": "secret-value"}))
    assert "secret-value" not in str(error.value)
    assert executor.records[0].status == "invalid_input"


def test_a_handler_failure_within_the_deadline_is_not_a_timeout():
    async def broken(args, deps):
        raise RuntimeError("boom")

    with pytest.raises(ToolExecutionError) as error:
        asyncio.run(make_executor(broken).call("search", {}))
    assert not isinstance(error.value, ToolTimeoutError)


# --- runner and graph ---


def test_a_denied_tool_is_visible_to_the_observer():
    events, llm = Events(), FakeLLM()
    with pytest.raises(ToolNotAllowed):
        asyncio.run(AgentRunner(llm, observer=events).run(AgentSpec("a", "i", tools=("missing",)), {}))
    assert [(e.type, e.error) for e in events.items] == [("run_started", None), ("run_failed", "ToolNotAllowed")]
    assert llm.calls == []


def test_a_cancelled_run_still_emits_run_failed():
    events = Events()

    class SlowLLM:
        async def generate(self, messages, *, json_mode=False):
            await asyncio.sleep(5)

    async def scenario():
        task = asyncio.create_task(AgentRunner(SlowLLM(), observer=events).run(SPEC, {}))
        await asyncio.sleep(0.05)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(scenario())
    assert [(e.type, e.error) for e in events.items][-1] == ("run_failed", "CancelledError")


def test_excluded_model_fields_never_reach_the_prompt():
    class Customer(BaseModel):
        name: str = "Ada"
        password: str = Field("hunter2", exclude=True)

    async def load(_):
        return [Customer()]

    llm = FakeLLM()
    asyncio.run(AgentRunner(llm).run(SPEC, {}, load_context=load))
    assert json.loads(llm.calls[0][1].content)["context"] == [{"name": "Ada"}]


def test_draft_answer_is_always_a_string():
    assert AgentResult(RunStatus.ANSWERED, 1.0, None).draft_answer == ""


# --- OpenAI-compatible adapter (HTTP is faked; no live provider) ---


def fake_post(monkeypatch, payload, status=200):
    async def post(_, url, **__):
        return httpx.Response(status, json=payload, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", post)


def generate(llm=None):
    llm = llm or OpenAICompatibleLLM("https://llm.example.test/v1", "k", "m")
    return asyncio.run(llm.generate([ChatMessage("user", "q")], json_mode=True))


@pytest.mark.parametrize(
    "payload",
    [
        [],
        None,
        "text",
        {},
        {"choices": []},
        {"choices": None},
        {"choices": [{"message": None}]},
        {"choices": [{"message": {"content": [1]}}]},
    ],
)
def test_malformed_provider_replies_raise_provider_error(monkeypatch, payload):
    fake_post(monkeypatch, payload)
    with pytest.raises(ProviderError):
        generate()


@pytest.mark.parametrize("usage", ["x", [1], {"prompt_tokens": "many"}])
def test_malformed_usage_is_ignored(monkeypatch, usage):
    fake_post(monkeypatch, {"choices": [{"message": {"content": "hi"}}], "usage": usage})
    assert generate() == LLMResponse("hi", "m")


def test_null_content_becomes_an_empty_reply(monkeypatch):
    fake_post(monkeypatch, {"choices": [{"message": {"content": None}}]})
    assert generate().content == ""


def test_http_status_is_reported(monkeypatch):
    fake_post(monkeypatch, {}, status=429)
    with pytest.raises(ProviderError, match="429"):
        generate()


def test_an_invalid_url_raises_provider_error():
    with pytest.raises(ProviderError):
        generate(OpenAICompatibleLLM("http://host.example.test:abc", "k", "m"))


def test_api_key_whitespace_is_stripped(monkeypatch):
    seen = {}

    async def post(_, url, **kwargs):
        seen.update(kwargs["headers"])
        data = {"choices": [{"message": {"content": "hi"}}]}
        return httpx.Response(200, json=data, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    generate(OpenAICompatibleLLM("https://llm.example.test/v1", " test-key\r\n", "m"))
    assert seen["Authorization"] == "Bearer test-key"


@pytest.mark.parametrize("bad", ["\n", "\x00", "é"])
def test_an_unsendable_api_key_is_rejected_without_being_shown(bad):
    secret = "-".join(["sk", "topsecret"])
    with pytest.raises(ValueError) as error:
        OpenAICompatibleLLM("https://llm.example.test/v1", f"{secret}{bad}tail", "m")
    assert secret not in "".join(traceback.format_exception_only(error.value))
