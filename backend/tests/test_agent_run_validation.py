"""CP2 behaviour through the run endpoint. DESTROYS all tables in TEST_DATABASE_URL."""

import json

import pytest

from app.integrations.llm.base import LLMResponse
from app.modules.ai import router as ai_router
from app.modules.ai.models import AgentRun, PendingQuestion
from tests.conftest import TEST_DATABASE_URL
from tests.test_agent_run_characterization import rows
from tests.test_integration import _reset

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set"),
]


@pytest.fixture
def run(client, monkeypatch):
    token = client.portal.call(_reset)["manager"]
    prompts = []

    def call(agent, message, answer="ok"):
        class FakeLLM:
            async def generate(self, messages, *, json_mode=False):
                prompts.append(json.loads(messages[1].content))
                return LLMResponse(json.dumps({"answer": answer, "confidence": 0.9}), "fake-model")

        monkeypatch.setattr(ai_router, "get_llm_provider", FakeLLM)
        response = client.post(
            f"/api/v1/ai/agents/{agent}/run",
            json={"message": message},
            headers={"Authorization": f"Bearer {token}"},
        )
        return response, prompts

    return call


@pytest.mark.parametrize("agent", ["customer_support", "manager_assistant"])
def test_one_character_message_runs_without_knowledge_context(run, agent):
    response, prompts = run(agent, "؟")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "succeeded"
    assert prompts == [{"input": {"message": "؟"}, "context": []}]


def test_null_answer_goes_to_a_human(client, run):
    response, _ = run("manager_assistant", "question", answer=None)
    assert response.status_code == 200, response.text
    assert (response.json()["status"], response.json()["answer"]) == ("awaiting_human", None)
    [agent_run] = rows(client, AgentRun)
    assert agent_run.output == {"answer": "", "confidence": 0.0}
    assert len(rows(client, PendingQuestion)) == 1
