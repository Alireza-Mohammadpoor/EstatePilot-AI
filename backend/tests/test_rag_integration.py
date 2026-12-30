"""Knowledge API, access control and the agent run together. DESTROYS all tables in TEST_DATABASE_URL."""

# ruff: noqa: F811  (the imported `api` fixture is used as a parameter)
import json

import pytest
from agentcore.testing import FakeLLM

from app.agents.common import tools as tools_module
from app.agents.common.tools import call_tool
from app.core.config import get_settings
from app.db.session import get_session_factory
from app.modules.ai import router as ai_router
from app.modules.ai.models import AgentRun, PendingQuestion
from app.modules.knowledge_base import router as kb_router
from tests.conftest import TEST_DATABASE_URL
from tests.test_agent_run_characterization import rows
from tests.test_integration import _property, api  # noqa: F401  (fixture)

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set"),
]


class Embedder:
    model = "fake"

    async def embed(self, texts):
        return [[1.0] + [0.0] * 1535 for _ in texts]


@pytest.fixture(autouse=True)
def embedder(monkeypatch):
    monkeypatch.setattr(kb_router, "get_embedding_provider", Embedder)
    monkeypatch.setattr(tools_module, "get_embedding_provider", Embedder)


def add(api, title, **extra):
    body = {"title": title, "source_type": "faq", "content": f"متن سند {title} برای آزمون", **extra}
    response = api("POST", "/knowledge/documents", who="manager", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def agent_titles(api):
    async def search():
        async with get_session_factory()() as session:
            found = await call_tool(session, ("search_knowledge",), "search_knowledge", {"query": "سند"})
            return {item["title"] for item in found}

    return api.portal.call(search)


def run_agent(api, monkeypatch, agent, who="manager", confidence=0.9):
    llm = FakeLLM(json.dumps({"answer": "پاسخ", "confidence": confidence}))
    monkeypatch.setattr(ai_router, "get_llm_provider", lambda: llm)
    response = api("POST", f"/ai/agents/{agent}/run", who=who, json={"message": "سؤال"})
    assert response.status_code == 200, response.text
    context = json.loads(llm.calls[0][1].content)["context"] if llm.calls else []
    return response.json(), {item["title"] for item in context}


def test_new_documents_are_internal_and_publishing_is_explicit(api):
    document = add(api, "داخلی")
    assert (document["visibility"], document["status"]) == ("internal", "indexed")
    assert agent_titles(api) == set()
    path = f"/knowledge/documents/{document['id']}"
    assert api("PATCH", path, json={"visibility": "public"}).status_code == 403  # agents cannot publish
    assert api("DELETE", path).status_code == 403
    assert api("PATCH", path, who="manager", json={"visibility": "public"}).status_code == 200
    assert agent_titles(api) == {"داخلی"}
    assert api("DELETE", path, who="manager").status_code == 204
    assert agent_titles(api) == set()


def test_customer_and_staff_agents_see_different_documents(api, monkeypatch):
    public = add(api, "عمومی", visibility="public")
    add(api, "محرمانه", source_type="policy")

    customer, seen = run_agent(api, monkeypatch, "customer_support")
    assert seen == {"عمومی"}
    assert customer["sources"] == [{"document_id": public["id"], "title": "عمومی"}]
    staff, seen = run_agent(api, monkeypatch, "manager_assistant")
    assert seen == {"عمومی", "محرمانه"} and len(staff["sources"]) == 2
    # The staff audience does not leak into the next run.
    assert run_agent(api, monkeypatch, "customer_support")[1] == {"عمومی"}
    assert agent_titles(api) == {"عمومی"}
    assert rows(api, AgentRun)[0].output["sources"]


def test_search_filters_and_customer_preview(api):
    add(api, "عمومی", visibility="public")
    add(api, "محرمانه", source_type="policy")

    def titles(**body):
        found = api("POST", "/knowledge/search", who="manager", json={"query": "سند", **body})
        return {item["title"] for item in found.json()}

    assert titles() == {"عمومی", "محرمانه"}
    assert titles(audience="customer") == {"عمومی"}
    assert titles(source_types=["policy"]) == {"محرمانه"}
    listed = api("GET", "/knowledge/documents?visibility=public", who="manager").json()
    assert [d["title"] for d in listed["items"]] == ["عمومی"]



@pytest.mark.parametrize(
    ("who", "expected_status"),
    [
        ("admin", 200),
        ("manager", 200),
        ("a1", 403),
        ("assistant", 403),
    ],
)
def test_knowledge_search_requires_manager_or_admin(api, who, expected_status):
    response = api(
        "POST",
        "/knowledge/search",
        who=who,
        json={"query": "security test"},
    )
    assert response.status_code == expected_status, response.text


def test_documents_of_unavailable_properties_are_hidden_from_customers(api):
    prop = api("POST", "/properties", json=_property("K1")).json()
    add(api, "ملک", visibility="public", property_id=prop["id"], source_type="property_description")
    assert agent_titles(api) == {"ملک"}
    assert api("PATCH", f"/properties/{prop['id']}", json={"status": "sold"}).status_code == 200
    assert agent_titles(api) == set()
    unknown = api("POST", "/knowledge/documents", who="manager", json={
        "title": "xx", "source_type": "faq", "content": "x" * 20, "property_id": str(prop["id"])[:-4] + "0000",
    })
    assert unknown.status_code == 422


def test_filtering_does_not_lose_results_behind_closer_hidden_documents(api):
    for number in range(8):
        add(api, f"پنهان {number}")
    add(api, "عمومی", visibility="public")
    found = api("POST", "/knowledge/search", who="manager", json={"query": "سند", "top_k": 1, "audience": "customer"})
    assert [item["title"] for item in found.json()] == ["عمومی"]


def test_upload(api):
    def upload(name, data, who="manager"):
        return api("POST", "/knowledge/documents/upload", who=who,
                   data={"title": "راهنما", "source_type": "guide"}, files={"file": (name, data)})

    document = upload("g.txt", "مراحل خرید ملک در دفتر".encode())
    assert document.status_code == 201, document.text
    assert (document.json()["visibility"], document.json()["status"]) == ("internal", "indexed")
    assert upload("g.exe", b"x" * 40).status_code == 422
    assert upload("g.txt", b"x" * 40, who="a1").status_code == 403


def test_crm_records_are_not_retrievable(api):
    assert api("POST", "/clients", json={"full_name": "مشتری سری", "phone": "09121234567"}).status_code == 201
    found = api("POST", "/knowledge/search", who="manager", json={"query": "مشتری سری"})
    assert found.json() == []


def test_required_context_sends_an_ungrounded_run_to_a_person(api, monkeypatch):
    monkeypatch.setattr(get_settings(), "rag_require_context", True)
    result, _ = run_agent(api, monkeypatch, "customer_support")
    assert result["status"] == "awaiting_human" and result["answer"] is None and "sources" not in result
    add(api, "عمومی", visibility="public")
    result, _ = run_agent(api, monkeypatch, "customer_support")
    assert result["status"] == "succeeded"
    assert len(rows(api, PendingQuestion)) == 1
