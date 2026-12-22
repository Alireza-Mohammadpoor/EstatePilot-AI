import uuid

import pytest
from sqlalchemy import Numeric

from app.core.permissions import DEFAULT_ROLE_PERMISSIONS
from app.core.security import InvalidTokenError, create_token, decode_token, hash_password, verify_password
from app.db.registry import Base
from app.utils.phone import normalize_phone


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


@pytest.mark.parametrize("path", ["properties", "clients", "leads", "tasks", "dashboard/summary", "auth/me"])
def test_protected_routes_require_auth(client, path):
    assert client.get(f"/api/v1/{path}").status_code == 401


def test_password_and_token_roundtrip():
    hashed = hash_password("a-long-test-password")
    assert verify_password("a-long-test-password", hashed)
    assert not verify_password("wrong", hashed)
    user_id = uuid.uuid4()
    assert decode_token(create_token(user_id, "access"), "access")["sub"] == str(user_id)
    with pytest.raises(InvalidTokenError):
        decode_token(create_token(user_id, "refresh"), "access")


def test_agent_role_is_restricted():
    agent = set(DEFAULT_ROLE_PERMISSIONS["agent"])
    assert "clients:write" in agent
    assert not agent & {"clients:read_all", "users:manage", "pending_questions:answer"}


@pytest.mark.parametrize(
    "raw", ["09121234567", "۰۹۱۲۱۲۳۴۵۶۷", "+98 912 123 4567", "00989121234567", "9121234567"]
)
def test_phone_normalization(raw):
    assert normalize_phone(raw) == "+989121234567"


def test_invalid_phone():
    with pytest.raises(ValueError):
        normalize_phone("0912")


def test_schema_matches_specification():
    required = {
        "users", "roles", "user_roles", "properties", "property_media", "property_features", "clients",
        "client_requirements", "leads", "activities", "viewings", "offers", "deals", "deal_participants",
        "tasks", "reminders", "conversations", "messages", "notifications", "agent_runs",
        "pending_questions", "knowledge_documents", "knowledge_chunks", "audit_logs",
    }
    assert required <= set(Base.metadata.tables)
    money = {"price", "rent", "deposit", "amount", "budget"}
    for table in Base.metadata.tables.values():
        assert not {"tenant_id", "organization_id"} & set(table.columns.keys())
        for column in table.columns:
            if money & set(column.name.split("_")) and not column.name.startswith("is_"):
                assert isinstance(column.type, Numeric), f"{table.name}.{column.name}"


def test_webhook_disabled_without_token(client):
    assert client.post("/api/v1/integrations/telegram/webhook", json={}).status_code == 503


def test_n8n_disabled_without_token(client):
    assert client.post("/api/v1/integrations/n8n/reminders/dispatch").status_code == 503
