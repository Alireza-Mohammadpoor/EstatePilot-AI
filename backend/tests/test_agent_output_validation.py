"""CP2: only a well-formed model reply may reach a client."""

import asyncio
import json

import pytest

from app.agents.common.graph import build_graph
from app.agents.registry import AGENTS
from app.core.enums import AgentName
from app.integrations.llm.base import LLMResponse


def run_graph(content):
    class FakeLLM:
        async def generate(self, messages, *, json_mode=False):
            return LLMResponse(content, "fake-model")

    async def load_context(_):
        return []

    graph = build_graph(AGENTS[AgentName.CUSTOMER_SUPPORT], FakeLLM(), load_context)
    return asyncio.run(graph.ainvoke({"input": {"message": "q"}}))


@pytest.mark.parametrize("answer", [None, "", "   \n\t", 42, True, ["a"], {"text": "a"}])
def test_answer_must_be_a_non_blank_string(answer):
    state = run_graph(json.dumps({"answer": answer, "confidence": 0.9}))
    assert (state["needs_human"], state["answer"], state["confidence"]) == (True, "", 0.0)


@pytest.mark.parametrize(
    "confidence",
    ["95", "1.01", "-0.1", "NaN", "Infinity", "-Infinity", '"inf"', '"nan"', '"high"', "null", "true",
     "[1]", "1" + "0" * 400],
)
def test_confidence_must_be_a_finite_number_from_zero_to_one(confidence):
    state = run_graph(f'{{"answer": "ok", "confidence": {confidence}}}')
    assert (state["needs_human"], state["answer"], state["confidence"]) == (True, "", 0.0)


@pytest.mark.parametrize("content", ['"text"', "7", "null", "[]", ""])
def test_reply_must_be_a_json_object(content):
    assert run_graph(content)["needs_human"] is True


@pytest.mark.parametrize("confidence,expected", [("1", 1.0), ("0.6", 0.6), ('"0.9"', 0.9)])
def test_valid_confidence_is_still_accepted(confidence, expected):
    state = run_graph(f'{{"answer": "ok", "confidence": {confidence}}}')
    assert (state["needs_human"], state["confidence"]) == (False, expected)


def test_valid_answer_is_returned_unchanged_and_extra_keys_are_ignored():
    state = run_graph(json.dumps({"answer": "  سلام\n", "confidence": 0.9, "note": "x"}))
    assert state["answer"] == "  سلام\n"
    assert state["needs_human"] is False
