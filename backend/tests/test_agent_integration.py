"""All five agents on agentcore, through the run endpoint. DESTROYS all tables in TEST_DATABASE_URL."""

import json
from types import SimpleNamespace

import pytest
from agentcore.testing import FakeLLM

from app.agents.common import tools as tools_module
from app.agents.common.tools import TOOLS
from app.agents.registry import AGENTS
from app.core.enums import AgentName
from app.modules.ai import router as ai_router
from app.modules.ai.models import AgentRun
from tests.conftest import TEST_DATABASE_URL
from tests.test_agent_run_characterization import rows
from tests.test_integration import _reset

needs_db = pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set")


@pytest.mark.parametrize("agent", list(AgentName))
def test_every_agent_uses_only_registered_read_only_tools(agent):
    for name in AGENTS[agent].tools:
        TOOLS.authorize(AGENTS[agent].tools, name)


@pytest.fixture
def run(client, monkeypatch):
    token = client.portal.call(_reset)["manager"]

    def call(agent, confidence=0.9):
        llm = FakeLLM(json.dumps({"answer": "پاسخ", "confidence": confidence}))
        monkeypatch.setattr(ai_router, "get_llm_provider", lambda: llm)
        response = client.post(
            f"/api/v1/ai/agents/{agent}/run",
            json={"message": "سؤال"},
            headers={"Authorization": f"Bearer {token}"},
        )
        return response, llm

    return call


@needs_db
@pytest.mark.integration
@pytest.mark.parametrize("agent", list(AgentName))
@pytest.mark.parametrize(
    "confidence,status,answer", [(0.9, "succeeded", "پاسخ"), (0.1, "awaiting_human", None)]
)
def test_every_agent_runs_end_to_end(run, agent, confidence, status, answer):
    response, llm = run(agent.value, confidence)
    assert response.status_code == 200, response.text
    assert set(response.json()) == {"run_id", "status", "answer", "pending_question_id"}
    assert (response.json()["status"], response.json()["answer"]) == (status, answer)
    assert llm.calls[0][0].content.startswith(AGENTS[agent].instructions)


@needs_db
@pytest.mark.integration
def test_knowledge_reaches_the_prompt_and_database_columns_are_unchanged(client, run, monkeypatch):
    async def retrieve(session, provider, query):
        return [SimpleNamespace(title="t", content="c", similarity=0.91234)]

    monkeypatch.setattr(tools_module, "get_embedding_provider", lambda: None)
    monkeypatch.setattr(tools_module, "retrieve", retrieve)
    response, llm = run("customer_support")
    assert response.status_code == 200, response.text
    assert json.loads(llm.calls[0][1].content)["context"] == [{"title": "t", "content": "c", "similarity": 0.912}]
    [agent_run] = rows(client, AgentRun)
    assert agent_run.output == {"answer": "پاسخ", "confidence": 0.9}
    assert (agent_run.tokens_in, agent_run.tokens_out, agent_run.tool_calls) == (None, None, None)
