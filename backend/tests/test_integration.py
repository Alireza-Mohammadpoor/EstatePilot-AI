"""End-to-end against a real database. DESTROYS all tables in TEST_DATABASE_URL."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.core.enums import ContentType
from app.core.permissions import DEFAULT_ROLE_PERMISSIONS
from app.core.security import create_token, hash_password
from app.db.registry import Base
from app.db.session import get_engine, get_session_factory
from app.integrations.telegram.inbound import IncomingMessage, record_incoming
from app.modules.clients.models import Client
from app.modules.knowledge_base.models import KnowledgeDocument
from app.modules.messages.models import Message
from app.modules.users.models import Role, User
from app.rag.ingestion import index_document
from app.rag.retrieval import retrieve
from tests.conftest import TEST_DATABASE_URL

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set"),
]


async def _reset() -> dict[str, str]:
    assert "test" in (make_url(get_settings().database_url).database or ""), "database name must contain 'test'"
    async with get_engine().begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    tokens = {}
    async with get_session_factory()() as session:
        roles = {n: Role(name=n, permissions=p) for n, p in DEFAULT_ROLE_PERMISSIONS.items()}
        for key, role in (("manager", "manager"), ("admin", "admin"), ("assistant", "assistant"), ("a1", "agent"), ("a2", "agent")):
            user = User(email=f"{key}@example.test", full_name=key,
                        hashed_password=hash_password("unused-test-password"), roles=[roles[role]])
            session.add(user)
            await session.flush()
            tokens[key] = create_token(user.id, "access")
        await session.commit()
    return tokens


@pytest.fixture
def api(client):
    tokens = client.portal.call(_reset)

    def call(method: str, path: str, who: str = "a1", **kwargs):
        return client.request(method, f"/api/v1{path}", headers={"Authorization": f"Bearer {tokens[who]}"}, **kwargs)

    call.portal = client.portal
    return call


def _property(code: str, **extra) -> dict:
    return {"code": code, "title": "آپارتمان تست", "listing_type": "sale", "property_type": "apartment",
            "status": "available", "sale_price": "5000000000", "city": "تهران", "bedrooms": 2,
            "location": {"latitude": 35.7, "longitude": 51.4}, **extra}


def test_properties_geo_and_matching(api):
    created = api("POST", "/properties", json=_property("P1"))
    assert created.status_code == 201, created.text
    assert created.json()["location"] == {"latitude": 35.7, "longitude": 51.4}
    assert api("POST", "/properties", json=_property("P1")).status_code == 409
    assert api("GET", "/properties?near_lat=35.701&near_lng=51.401").json()["total"] == 1
    assert api("GET", "/properties?near_lat=36.5&near_lng=52").json()["total"] == 0
    path = f"/properties/{created.json()['id']}"
    assert api("PATCH", path, who="a2", json={"title": "تغییر"}).status_code == 403
    assert api("PATCH", path, json={"sale_price": "4500000000"}).status_code == 200

    buyer = api("POST", "/clients", json={"full_name": "خریدار تست", "phone": "09121234567"}).json()
    assert buyer["phone"] == "+989121234567"
    requirement = api("POST", f"/crm/clients/{buyer['id']}/requirements", json={
        "listing_type": "sale", "max_price": "6000000000", "min_bedrooms": 2,
        "center": {"latitude": 35.7, "longitude": 51.4}, "radius_m": 1000,
    })
    assert requirement.status_code == 201, requirement.text
    matches = api("GET", f"/crm/requirements/{requirement.json()['id']}/matches").json()
    assert [m["property"]["code"] for m in matches] == ["P1"]
    assert api("GET", f"/crm/clients/{buyer['id']}/profile").status_code == 200


def test_agents_only_see_their_own_clients(api):
    created = api("POST", "/clients", json={"full_name": "مشتری خصوصی"}).json()
    assert api("GET", "/clients", who="a2").json()["total"] == 0
    assert api("GET", f"/clients/{created['id']}", who="a2").status_code == 404
    assert api("GET", "/clients", who="manager").json()["total"] == 1
    assert api("GET", "/analytics/agent-performance").status_code == 403
    assert api("GET", "/analytics/agent-performance", who="manager").status_code == 200


def test_business_endpoints(api):
    client_id = api("POST", "/clients", json={"full_name": "مشتری"}).json()["id"]
    property_id = api("POST", "/properties", json=_property("P2")).json()["id"]
    soon = (datetime.now(UTC) + timedelta(days=1)).isoformat()
    lead = api("POST", "/leads", json={"client_id": client_id})
    assert lead.status_code == 201, lead.text
    assert api("PATCH", f"/leads/{lead.json()['id']}", json={"stage": "lost"}).json()["closed_at"]
    for path, body in (
        ("/viewings", {"property_id": property_id, "client_id": client_id, "scheduled_at": soon}),
        ("/offers", {"property_id": property_id, "client_id": client_id, "offered_price": "1000"}),
        ("/deals", {"property_id": property_id, "client_id": client_id, "deal_type": "sale"}),
        ("/tasks", {"title": "پیگیری", "client_id": client_id}),
        ("/activities", {"type": "note", "client_id": client_id, "body": "یادداشت"}),
    ):
        response = api("POST", path, json=body)
        assert response.status_code == 201, (path, response.text)
        assert api("GET", path).json()["total"] == 1
    assert api("GET", "/dashboard/summary").json()["viewings_next_7_days"] == 1
    assert api("POST", "/reminders", json={"message": "تماس", "remind_at": soon}).status_code == 201
    document = api("POST", "/knowledge/documents", who="manager",
                   json={"title": "پرسش", "source_type": "faq", "content": "متن نمونه برای آزمون"})
    assert document.json()["status"] == "pending"
    assert api("POST", "/ai/agents/manager_assistant/run", json={"message": "سلام"}).status_code == 503


def test_telegram_linking_is_idempotent_and_safe(api):
    async def scenario():
        base = dict(full_name="TG", username=None, text="سلام")
        async with get_session_factory()() as session:
            session.add(Client(full_name="موجود", phone="+989121234567"))
            await session.commit()
            msg = IncomingMessage(chat_id=10, user_id=10, message_id=1, contact_phone="09121234567",
                                  content_type=ContentType.CONTACT, **base)
            first = await record_incoming(session, msg)
            await session.commit()
            again = await record_incoming(session, msg)
            # A second Telegram account sharing the same number must not take over the record.
            other = await record_incoming(session, IncomingMessage(
                chat_id=11, user_id=11, message_id=1, contact_phone="09121234567", **base))
            await session.commit()
            count = await session.scalar(select(func.count()).select_from(Message))
            return first.is_new_client, again.duplicate, other.client.id != first.client.id, count

    assert api.portal.call(scenario) == (False, True, True, 2)


def test_vector_retrieval(api):
    class FakeEmbedder:
        model = "fake"

        async def embed(self, texts):
            return [[1.0] + [0.0] * 1535 for _ in texts]

    async def scenario():
        async with get_session_factory()() as session:
            doc = KnowledgeDocument(title="قوانین", source_type="policy", content="متن آیین‌نامه.", content_hash="x")
            session.add(doc)
            await session.flush()
            await index_document(session, doc, FakeEmbedder())
            await session.flush()
            return await retrieve(session, FakeEmbedder(), "آیین‌نامه")

    result = api.portal.call(scenario)
    assert result[0].title == "قوانین" and result[0].similarity > 0.99
