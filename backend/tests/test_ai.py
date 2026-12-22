import asyncio
import json

import pytest

from app.agents.common.graph import build_graph
from app.agents.common.tools import call_tool
from app.agents.registry import AGENTS
from app.core.enums import AgentName
from app.integrations.llm.base import ChatMessage, LLMResponse, ProviderNotConfigured
from app.integrations.llm.factory import get_llm_provider
from app.rag.chunking import chunk_text


class FakeLLM:
    def __init__(self, content: str):
        self.content = content

    async def generate(self, messages, *, json_mode=False):
        return LLMResponse(self.content, "fake")


async def _no_context(_):
    return []


@pytest.mark.parametrize(
    "content,needs_human",
    [
        (json.dumps({"answer": "بله", "confidence": 0.9}), False),
        (json.dumps({"answer": "شاید", "confidence": 0.2}), True),
        ("not json", True),
    ],
)
def test_guardrail_routes_uncertain_answers_to_human(content, needs_human):
    graph = build_graph(AGENTS[AgentName.CUSTOMER_SUPPORT], FakeLLM(content), _no_context)
    state = asyncio.run(graph.ainvoke({"input": {"message": "سؤال"}}))
    assert state["needs_human"] is needs_human


def test_all_agents_registered():
    assert set(AGENTS) == set(AgentName)


def test_unconfigured_llm_fails_loudly():
    with pytest.raises(ProviderNotConfigured):
        asyncio.run(get_llm_provider().generate([ChatMessage("user", "hi")]))


def test_tools_are_allow_listed():
    with pytest.raises(PermissionError):
        asyncio.run(call_tool(None, ("search_knowledge",), "run_sql", {}))


def test_chunking_respects_size_and_keeps_content():
    text = " ".join(f"این جمله شماره {i} است؟" for i in range(100))
    chunks = chunk_text(text, max_chars=200, overlap=40)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)
    assert "99" in chunks[-1]
