"""Characterization of POST /ai/agents/{name}/run. DESTROYS all tables in TEST_DATABASE_URL."""

import json

import pytest
from sqlalchemy import select

from app.db.session import get_session_factory
from app.integrations.llm.base import LLMResponse, ProviderError, ProviderNotConfigured
from app.modules.ai import router as ai_router
from app.modules.ai.models import AgentRun, PendingQuestion
from tests.conftest import TEST_DATABASE_URL
from tests.test_integration import _reset

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set"),
]

RUN_PATH = "/api/v1/ai/agents/manager_assistant/run"
MESSAGE = "ساعت کاری؟"


class FakeLLM:
    def __init__(self, confidence: float = 0.9, error: Exception | None = None):
        self.confidence, self.error = confidence, error

    async def generate(self, messages, *, json_mode=False):
        if self.error:
            raise self.error
        return LLMResponse(json.dumps({"answer": "پاسخ", "confidence": self.confidence}), "fake-model")


@pytest.fixture
def run(client, monkeypatch):
    token = client.portal.call(_reset)["manager"]

    def call(llm=None):
        if llm is not None:
            monkeypatch.setattr(ai_router, "get_llm_provider", lambda: llm)
        return client.post(RUN_PATH, json={"message": MESSAGE}, headers={"Authorization": f"Bearer {token}"})

    return call


def rows(client, model) -> list:
    async def fetch():
        async with get_session_factory()() as session:
            return list(await session.scalars(select(model)))

    return client.portal.call(fetch)


def test_success(client, run):
    response = run(FakeLLM(0.9))
    assert response.status_code == 200, response.text
    [agent_run] = rows(client, AgentRun)
    assert response.json() == {
        "run_id": str(agent_run.id), "status": "succeeded", "answer": "پاسخ", "pending_question_id": None,
    }
    assert agent_run.status == "succeeded"
    assert agent_run.input == {"message": MESSAGE}
    assert agent_run.output == {"answer": "پاسخ", "confidence": 0.9}
    assert agent_run.model == "fake-model"
    assert agent_run.finished_at is not None
    assert rows(client, PendingQuestion) == []


def test_low_confidence_creates_a_pending_question(client, run):
    response = run(FakeLLM(0.2))
    assert response.status_code == 200, response.text
    [agent_run] = rows(client, AgentRun)
    [question] = rows(client, PendingQuestion)
    assert response.json() == {
        "run_id": str(agent_run.id), "status": "awaiting_human", "answer": None,
        "pending_question_id": str(question.id),
    }
    assert agent_run.status == "awaiting_human"
    assert agent_run.output == {"answer": "پاسخ", "confidence": 0.2}  # draft is kept, not returned
    assert (question.question, question.status, question.agent_run_id) == (MESSAGE, "open", agent_run.id)


def test_provider_failure_returns_502_and_keeps_the_failed_run(client, run):
    response = run(FakeLLM(error=ProviderError("LLM request failed: X")))
    assert response.status_code == 502
    assert response.json() == {"detail": "AI provider request failed"}
    [agent_run] = rows(client, AgentRun)
    assert (agent_run.status, agent_run.error) == ("failed", "LLM request failed: X")
    assert agent_run.finished_at is not None
    assert rows(client, PendingQuestion) == []


def test_unconfigured_provider_returns_503_and_saves_nothing(client, run):
    response = run()  # real factory with LLM_PROVIDER=none
    assert response.status_code == 503
    assert response.json() == {"detail": "No LLM provider configured (set LLM_PROVIDER)"}
    assert rows(client, AgentRun) == []


def test_factory_configuration_error_returns_503(client, run, monkeypatch):
    def broken():
        raise ProviderNotConfigured("incomplete")

    monkeypatch.setattr(ai_router, "get_llm_provider", broken)
    response = run()
    assert response.status_code == 503
    assert response.json() == {"detail": "incomplete"}
    assert rows(client, AgentRun) == []
