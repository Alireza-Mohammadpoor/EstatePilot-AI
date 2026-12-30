"""CRM record-level authorization. DESTROYS all tables in TEST_DATABASE_URL (same guard as test_integration)."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import asyncpg
import pytest
from sqlalchemy import func, select
from sqlalchemy.engine import make_url

from app.core.permissions import DEFAULT_ROLE_PERMISSIONS
from app.core.security import create_token
from app.db.session import get_session_factory
from app.modules.activities.models import Activity
from app.modules.offers.models import Offer
from app.modules.users.models import Role, User
from tests.conftest import TEST_DATABASE_URL
from tests.test_integration import _property, _reset

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set"),
]

SOON = (datetime.now(UTC) + timedelta(days=1)).isoformat()
RESOURCES = ["clients", "leads", "viewings", "offers", "deals", "tasks", "activities"]


async def _add_users() -> tuple[dict, dict]:
    async with get_session_factory()() as session:
        roles = {r.name: r for r in await session.scalars(select(Role))}
        for name in DEFAULT_ROLE_PERMISSIONS:
            if name not in roles:
                roles[name] = Role(name=name, permissions=DEFAULT_ROLE_PERMISSIONS[name])
        extra = (("root", None, True),)
        for key, role, superuser in extra:
            session.add(User(email=f"{key}@example.test", full_name=key, hashed_password="x",
                             is_superuser=superuser, roles=[roles[role]] if role else []))
        await session.flush()
        users = list(await session.scalars(select(User)))
        await session.commit()
    return ({u.full_name: str(u.id) for u in users},
            {u.full_name: create_token(u.id, "access") for u in users})


class World:
    """Agent a1 owns one record of every kind; a2 is another agent with an own client."""

    def __init__(self, client):
        client.portal.call(_reset)
        self.portal = client.portal
        self.http = client
        self.users, self.tokens = client.portal.call(_add_users)
        self.prop = self.make("/properties", "a1", _property("A1"))
        self.prop2 = self.make("/properties", "a2", _property("A2"))
        self.client = self.make("/clients", "a1", {"full_name": "customer of a1"})
        self.client2 = self.make("/clients", "a2", {"full_name": "customer of a2"})
        base = {"client_id": self.client, "property_id": self.prop}
        self.lead = self.make("/leads", "a1", {"client_id": self.client})
        self.deal = self.make("/deals", "a1", {**base, "deal_type": "sale"})
        self.viewing = self.make("/viewings", "a1", {**base, "scheduled_at": SOON})
        self.offer = self.make("/offers", "a1", {**base, "offered_price": "1000", "deal_id": self.deal})
        self.task = self.make("/tasks", "a1", {"title": "follow up", "client_id": self.client})
        self.activity = self.make("/activities", "a1", {"type": "note", "client_id": self.client, "body": "private"})
        self.ids = dict(zip(RESOURCES, (self.client, self.lead, self.viewing, self.offer, self.deal,
                                        self.task, self.activity), strict=True))

    def __call__(self, method, path, who="a1", **kwargs):
        headers = {"Authorization": f"Bearer {self.tokens[who]}"} if who else {}
        return self.http.request(method, f"/api/v1{path}", headers=headers, **kwargs)

    def make(self, path, who, body) -> str:
        response = self("POST", path, who, json=body)
        assert response.status_code == 201, (who, path, response.text)
        return response.json()["id"]

    def total(self, resource) -> int:
        return self("GET", f"/{resource}", "manager").json()["total"]


@pytest.fixture
def w(client):
    return World(client)


PATCHES = {
    "clients": {"full_name": "changed"}, "leads": {"stage": "lost"}, "viewings": {"status": "cancelled"},
    "offers": {"status": "rejected"}, "deals": {"stage": "cancelled"}, "tasks": {"status": "done"},
    "activities": {"body": "changed"},
}


# --- direct access to a colleague's records ---------------------------------------------------------

@pytest.mark.parametrize("resource", RESOURCES)
def test_colleague_record_cannot_be_read_listed_changed_or_deleted(w, resource):
    path = f"/{resource}/{w.ids[resource]}"
    before = w("GET", path, "manager").json()
    assert w("GET", path, "a2").status_code == 404
    listed = w("GET", f"/{resource}", "a2").json()["items"]
    assert w.ids[resource] not in [row["id"] for row in listed]
    assert w("PATCH", path, "a2", json=PATCHES[resource]).status_code == 404
    assert w("DELETE", path, "a2").status_code == 405  # the API exposes no delete operation
    assert w("GET", path, "manager").json() == before


def test_colleague_profile_requirements_and_matches_are_hidden(w):
    requirement = w.make(f"/crm/clients/{w.client}/requirements", "a1", {"listing_type": "sale"})
    assert w("GET", f"/crm/clients/{w.client}/profile", "a2").status_code == 404
    assert w("GET", f"/crm/requirements/{requirement}/matches", "a2").status_code == 404
    assert w("POST", f"/crm/clients/{w.client}/requirements", "a2", json={"listing_type": "sale"}).status_code == 404


# --- creating records on top of a colleague's customer ----------------------------------------------

def _creations(w, client_id):
    base = {"client_id": client_id, "property_id": w.prop2}
    return {
        "leads": {"client_id": client_id},
        "viewings": {**base, "scheduled_at": SOON},
        "offers": {**base, "offered_price": "1"},
        "deals": {**base, "deal_type": "sale"},
        "tasks": {"title": "intrude", "client_id": client_id},
        "activities": {"type": "note", "client_id": client_id},
    }


@pytest.mark.parametrize("resource", RESOURCES[1:])
def test_cannot_create_for_colleague_customer(w, resource):
    before = w.total(resource)
    response = w("POST", f"/{resource}", "a2", json=_creations(w, w.client)[resource])
    assert response.status_code == 404, response.text
    assert w.total(resource) == before
    # An id that does not exist answers identically, so nothing about existence leaks.
    missing = w("POST", f"/{resource}", "a2", json=_creations(w, str(uuid.uuid4()))[resource])
    assert (missing.status_code, missing.json()) == (response.status_code, response.json())


@pytest.mark.parametrize("resource,link,target", [
    ("viewings", "lead_id", "lead"), ("deals", "lead_id", "lead"), ("offers", "deal_id", "deal"),
    ("offers", "parent_offer_id", "offer"), ("tasks", "lead_id", "lead"), ("tasks", "deal_id", "deal"),
    ("activities", "lead_id", "lead"), ("activities", "deal_id", "deal"),
])
def test_cannot_reach_colleague_records_through_indirect_links(w, resource, link, target):
    before = w.total(resource)
    body = {**_creations(w, w.client2)[resource], link: getattr(w, target)}  # own client, foreign parent
    assert w("POST", f"/{resource}", "a2", json=body).status_code == 404
    if resource in ("tasks", "activities"):  # parent only, no client id at all
        body.pop("client_id")
        assert w("POST", f"/{resource}", "a2", json=body).status_code == 404
    assert w.total(resource) == before


@pytest.mark.parametrize("resource,link,target", [
    ("leads", "client_id", "client"), ("viewings", "client_id", "client"), ("viewings", "lead_id", "lead"),
    ("offers", "client_id", "client"), ("offers", "deal_id", "deal"), ("deals", "client_id", "client"),
    ("tasks", "client_id", "client"), ("tasks", "deal_id", "deal"), ("activities", "client_id", "client"),
])
def test_cannot_repoint_own_record_at_colleague_data(w, resource, link, target):
    own = w.make(f"/{resource}", "a2", _creations(w, w.client2)[resource])
    before = w("GET", f"/{resource}/{own}", "a2").json()
    response = w("PATCH", f"/{resource}/{own}", "a2", json={link: getattr(w, target)})
    assert response.status_code == 404, response.text
    assert w("GET", f"/{resource}/{own}", "a2").json() == before


def test_reminder_cannot_be_attached_to_colleague_task(w):
    body = {"message": "x", "remind_at": SOON, "task_id": w.task}
    assert w("POST", "/reminders", "a2", json=body).status_code == 404
    assert w("POST", "/reminders", "a2", json={**body, "task_id": str(uuid.uuid4())}).status_code == 404
    assert w("POST", "/reminders", "a1", json=body).status_code == 201
    assert w("POST", "/reminders", "manager", json=body).status_code == 201


# --- ownership manipulation -------------------------------------------------------------------------

@pytest.mark.parametrize("resource,field", [
    ("clients", "assigned_agent_id"), ("leads", "assigned_agent_id"), ("viewings", "agent_id"),
    ("deals", "agent_id"), ("tasks", "assignee_id"), ("offers", "created_by_id"), ("activities", "user_id"),
])
def test_agent_cannot_choose_or_change_the_owner(w, resource, field):
    body = {"full_name": "new one"} if resource == "clients" else _creations(w, w.client2)[resource]
    own = w.make(f"/{resource}", "a2", {**body, field: w.users["a1"]})
    path = f"/{resource}/{own}"
    assert w("GET", path, "manager").json()[field] == w.users["a2"]
    assert w("PATCH", path, "a2", json={field: w.users["a1"]}).status_code == 200
    assert w("GET", path, "manager").json()[field] == w.users["a2"]


def test_property_ownership_fields(w):
    path = f"/properties/{w.prop2}"
    assert w("PATCH", path, "a2", json={"assigned_agent_id": w.users["a1"]}).status_code == 200
    assert w("GET", path, "a2").json()["assigned_agent_id"] == w.users["a2"]
    assert w("PATCH", path, "a2", json={"owner_client_id": w.client}).status_code == 404
    assert w("POST", "/properties", "a2", json=_property("X", owner_client_id=w.client)).status_code == 404
    assert w("GET", path, "a2").json()["owner_client_id"] is None
    assert w("PATCH", path, "a2", json={"owner_client_id": w.client2}).status_code == 200
    reassigned = w("PATCH", path, "manager", json={"assigned_agent_id": w.users["a1"], "owner_client_id": w.client})
    assert reassigned.json()["assigned_agent_id"] == w.users["a1"]
    # The new listing agent may keep editing although the recorded owner is not their client.
    assert w("PATCH", path, "a2", json={"title": "not mine any more"}).status_code == 403


# --- legitimate work --------------------------------------------------------------------------------

@pytest.mark.parametrize("resource", RESOURCES)
def test_owner_can_read_and_update(w, resource):
    path = f"/{resource}/{w.ids[resource]}"
    assert w("GET", path).status_code == 200
    assert w("PATCH", path, json=PATCHES[resource]).status_code == 200


def test_owner_can_link_a_full_chain_and_use_colleague_listings(w):
    base = {"client_id": w.client, "property_id": w.prop}
    w.make("/viewings", "a1", {**base, "lead_id": w.lead, "scheduled_at": SOON})
    w.make("/viewings", "a1", {**base, "property_id": w.prop2, "scheduled_at": SOON})  # shared listings
    w.make("/offers", "a1", {**base, "deal_id": w.deal, "parent_offer_id": w.offer, "offered_price": "2"})
    w.make("/tasks", "a1", {"title": "chain", "client_id": w.client, "lead_id": w.lead, "deal_id": w.deal})
    w.make("/activities", "a1", {"type": "note", "deal_id": w.deal})
    w.make("/activities", "a1", {"type": "note", "property_id": w.prop2})


def test_missing_property_is_rejected(w):
    body = {"client_id": w.client, "property_id": str(uuid.uuid4()), "scheduled_at": SOON}
    assert w("POST", "/viewings", json=body).status_code == 404


@pytest.mark.parametrize("who", ["manager", "admin", "root"])
def test_management_access(w, who):
    for resource in RESOURCES:
        path = f"/{resource}/{w.ids[resource]}"
        assert w("GET", path, who).status_code == 200, resource
        assert w("PATCH", path, who, json=PATCHES[resource]).status_code == 200, resource
    for resource, body in _creations(w, w.client).items():
        w.make(f"/{resource}", who, body)
    assert w("GET", f"/crm/clients/{w.client}/profile", who).status_code == 200
    moved = w("PATCH", f"/deals/{w.deal}", who, json={"agent_id": w.users["a2"]})
    assert moved.json()["agent_id"] == w.users["a2"]


def test_links_must_belong_together_even_for_managers(w):
    for resource, body in (
        ("viewings", {**_creations(w, w.client2)["viewings"], "lead_id": w.lead}),
        ("offers", {**_creations(w, w.client2)["offers"], "deal_id": w.deal}),
        ("offers", {**_creations(w, w.client)["offers"], "deal_id": w.deal}),  # other property
        ("tasks", {"title": "mixed", "client_id": w.client2, "deal_id": w.deal}),
    ):
        assert w("POST", f"/{resource}", "manager", json=body).status_code == 422, (resource, body)
    assert w("PATCH", f"/offers/{w.offer}", "manager", json={"parent_offer_id": w.offer}).status_code == 422


def test_rent_offers_must_match_the_deal_property_too(w):
    body = {"client_id": w.client, "property_id": w.prop2, "deal_id": w.deal, "offered_monthly_rent": "5"}
    assert w("POST", "/offers", "manager", json=body).status_code == 422


def test_delegated_work_is_usable_but_grants_nothing_more(w):
    base = {"client_id": w.client, "property_id": w.prop, "agent_id": w.users["a2"]}
    viewing = w.make("/viewings", "manager", {**base, "scheduled_at": SOON})
    deal = w.make("/deals", "manager", {**base, "deal_type": "sale"})
    task = w.make("/tasks", "manager", {"title": "cover", "client_id": w.client, "assignee_id": w.users["a2"]})
    assert w("PATCH", f"/viewings/{viewing}", "a2", json={"status": "completed"}).status_code == 200
    # Re-sending unchanged links (full-object PATCH) is fine.
    assert w("PATCH", f"/deals/{deal}", "a2", json={"client_id": w.client, "stage": "agreed"}).status_code == 200
    assert w("PATCH", f"/tasks/{task}", "a2", json={"status": "done"}).status_code == 200
    assert w("GET", f"/clients/{w.client}", "a2").status_code == 404
    assert w("POST", "/offers", "a2", json={**_creations(w, w.client)["offers"], "deal_id": deal}).status_code == 404
    # ...and the delegate cannot move the record away from the customer.
    assert w("PATCH", f"/deals/{deal}", "a2", json={"client_id": w.client2}).status_code == 404


def test_assistant_keeps_scheduling_but_not_hidden_records(w):
    w.make("/viewings", "assistant", _creations(w, w.client)["viewings"])
    w.make("/tasks", "assistant", {"title": "call", "client_id": w.client, "assignee_id": w.users["a1"]})
    w.make("/activities", "assistant", {"type": "note", "client_id": w.client})
    assert w("PATCH", f"/tasks/{w.task}", "assistant", json={"priority": "high"}).status_code == 200
    # The assistant role has no leads:read_all / deals:read_all.
    for link, value in (("lead_id", w.lead), ("deal_id", w.deal)):
        body = {"title": "hidden", "client_id": w.client, link: value}
        assert w("POST", "/tasks", "assistant", json=body).status_code == 404
    assert w("POST", "/deals", "assistant", json=_creations(w, w.client)["deals"]).status_code == 403


# --- customer profile and ownership changes ---------------------------------------------------------

def test_profile_does_not_bypass_resource_permissions(w):
    profile = w("GET", f"/crm/clients/{w.client}/profile", "assistant").json()
    assert profile["leads"] == [] and profile["activities"] == []
    assert [t["id"] for t in profile["open_tasks"]] == [w.task]  # assistant has tasks:read_all


def test_client_owner_sees_the_whole_history(w):
    w.make("/activities", "manager", {"type": "note", "client_id": w.client, "body": "from manager"})
    profile = w("GET", f"/crm/clients/{w.client}/profile").json()
    assert len(profile["activities"]) == 2 and len(profile["leads"]) == 1


def test_reassigning_a_client_moves_notes_and_offers(w):
    moved = w("PATCH", f"/clients/{w.client}", "manager", json={"assigned_agent_id": w.users["a2"]})
    assert moved.status_code == 200
    for resource in ("activities", "offers"):  # author-owned: authorship alone is not enough
        assert w("GET", f"/{resource}/{w.ids[resource]}").status_code == 404
        assert w("PATCH", f"/{resource}/{w.ids[resource]}", json=PATCHES[resource]).status_code == 404
        assert w("GET", f"/{resource}").json()["total"] == 0
    profile = w("GET", f"/crm/clients/{w.client}/profile", "a2").json()
    assert [a["id"] for a in profile["activities"]] == [w.activity]


def test_rows_planted_before_the_fix_are_closed_to_their_author(w):
    async def plant():
        async with get_session_factory()() as session:
            author = uuid.UUID(w.users["a2"])
            note = Activity(type="note", client_id=uuid.UUID(w.client), user_id=author)
            via_deal = Activity(type="note", deal_id=uuid.UUID(w.deal), user_id=author)
            offer = Offer(client_id=uuid.UUID(w.client), property_id=uuid.UUID(w.prop), created_by_id=author,
                          offered_price=1)
            session.add_all([note, via_deal, offer])
            await session.commit()
            return str(note.id), str(via_deal.id), str(offer.id)

    note, via_deal, offer = w.portal.call(plant)
    for resource, item in (("activities", note), ("activities", via_deal), ("offers", offer)):
        assert w("GET", f"/{resource}/{item}", "a2").status_code == 404
        assert w("PATCH", f"/{resource}/{item}", "a2", json=PATCHES[resource]).status_code == 404
        assert w("GET", f"/{resource}/{item}", "manager").status_code == 200
    assert w("GET", "/activities", "a2").json()["total"] == 0

    async def count():
        async with get_session_factory()() as session:
            return await session.scalar(select(func.count()).select_from(Activity))

    assert w.portal.call(count) == 3  # nothing is removed


# --- concurrency ------------------------------------------------------------------------------------

@pytest.mark.parametrize("method,resource", [("POST", "tasks"), ("PATCH", "offers"), ("PATCH", "activities")])
def test_permission_check_waits_for_a_concurrent_reassignment(w, method, resource):
    """a1 writes while a manager's reassignment is uncommitted: the check must see the committed owner."""
    url = make_url(TEST_DATABASE_URL)

    async def scenario():
        conn = await asyncpg.connect(user=url.username, password=url.password, host=url.host,
                                     port=url.port or 5432, database=url.database)
        try:
            tx = conn.transaction()
            await tx.start()
            await conn.execute("UPDATE clients SET assigned_agent_id = $1 WHERE id = $2",
                               uuid.UUID(w.users["a2"]), uuid.UUID(w.client))
            path, body = f"/{resource}", {"title": "race", "client_id": w.client}
            if method == "PATCH":
                path, body = f"{path}/{w.ids[resource]}", PATCHES[resource]
            request = asyncio.get_running_loop().run_in_executor(None, lambda: w(method, path, json=body))
            await asyncio.sleep(1)
            waited = not request.done()
            await tx.commit()
            return waited, await request
        finally:
            await conn.close()

    waited, response = asyncio.run(scenario())
    assert waited and response.status_code == 404, (waited, response.status_code)


# --- unauthenticated --------------------------------------------------------------------------------

def test_unauthenticated_requests_are_rejected(w):
    calls = [("POST", "/properties"), ("PATCH", f"/properties/{w.prop}"), ("POST", "/reminders"),
             ("GET", f"/crm/clients/{w.client}/profile"), ("POST", f"/crm/clients/{w.client}/requirements"),
             ("GET", f"/crm/requirements/{uuid.uuid4()}/matches")]
    for resource in RESOURCES:
        item = f"/{resource}/{w.ids[resource]}"
        calls += [("GET", f"/{resource}"), ("POST", f"/{resource}"), ("GET", item), ("PATCH", item)]
    for method, path in calls:
        assert w(method, path, None, json={}).status_code == 401, (method, path)
