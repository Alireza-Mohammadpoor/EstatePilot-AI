import asyncio

import httpx
import pytest

from agentcore.errors import ProviderError, ProviderNotConfigured
from agentcore.llm import ChatMessage, LLMResponse, UnconfiguredLLM
from agentcore.providers.openai_compatible import OpenAICompatibleLLM
from agentcore.runner import AgentRunner
from agentcore.spec import DEFAULT_OUTPUT_RULES, AgentSpec
from agentcore.testing import FakeLLM

SPEC = AgentSpec(name="demo", instructions="Help.")


def test_runner_builds_the_prompt_from_the_spec():
    llm = FakeLLM()
    state = asyncio.run(AgentRunner(llm).run(SPEC, {"message": "q"}))
    assert state["answer"] == "ok" and state["needs_human"] is False
    assert llm.calls[0][0] == ChatMessage("system", f"Help.\n{DEFAULT_OUTPUT_RULES}")


def test_output_rules_are_configurable():
    llm = FakeLLM()
    asyncio.run(AgentRunner(llm).run(AgentSpec("demo", "Help.", output_rules="Rules."), {}))
    assert llm.calls[0][0].content == "Help.\nRules."


def test_unconfigured_llm_fails_when_used():
    with pytest.raises(ProviderNotConfigured, match="custom"):
        asyncio.run(UnconfiguredLLM("custom").generate([]))


@pytest.mark.parametrize("status,ok", [(200, True), (500, False)])
def test_openai_adapter(monkeypatch, status, ok):
    async def post(_, url, **__):
        data = {"choices": [{"message": {"content": "hi"}}]}
        return httpx.Response(status, json=data, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.AsyncClient, "post", post)
    llm = OpenAICompatibleLLM("https://llm.example.test/v1", "k", "m")
    if ok:
        assert asyncio.run(llm.generate([ChatMessage("user", "q")])) == LLMResponse("hi", "m")
    else:
        with pytest.raises(ProviderError):
            asyncio.run(llm.generate([ChatMessage("user", "q")]))
