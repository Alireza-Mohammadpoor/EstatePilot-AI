"""Upgrading a populated 0002 database keeps its data. DESTROYS everything in TEST_DATABASE_URL."""

import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from tests.conftest import TEST_DATABASE_URL

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set"),
]

TABLES = ("clients", "conversations", "messages", "property_searches", "telegram_updates", "knowledge_documents")


def alembic(*args: str) -> str:
    done = subprocess.run(
        [sys.executable, "-m", "alembic", *args], cwd=Path(__file__).parents[1], capture_output=True, text=True,
        env={**os.environ, "DATABASE_URL": TEST_DATABASE_URL},
    )
    assert done.returncode == 0, done.stdout + done.stderr
    return done.stdout


def sql(*statements: str) -> list:
    async def run():
        engine = create_async_engine(TEST_DATABASE_URL)
        async with engine.begin() as conn:
            results = [await conn.execute(text(s)) for s in statements]
            rows = [r.fetchall() if r.returns_rows else [] for r in results]
        await engine.dispose()
        return rows

    return asyncio.run(run())


def snapshot() -> list:
    # visibility is the one column 0003 adds, so it is left out of the comparison
    return sql(*[f"SELECT to_jsonb(t) - 'visibility' FROM {name} t ORDER BY 1" for name in TABLES])


def test_upgrade_from_the_live_revision_preserves_data():
    assert "test" in make_url(TEST_DATABASE_URL).database, "database name must contain 'test'"
    sql("DROP SCHEMA public CASCADE", "CREATE SCHEMA public")
    alembic("upgrade", "0002")
    sql(
        "INSERT INTO clients (id, full_name, source) VALUES (gen_random_uuid(), 'مشتری', 'telegram')",
        "INSERT INTO conversations (id, client_id, channel, external_chat_id) "
        "SELECT gen_random_uuid(), id, 'telegram', 5 FROM clients",
        "INSERT INTO messages (id, conversation_id, direction, sender_type, content_type, content) "
        "SELECT gen_random_uuid(), id, 'inbound', 'client', 'text', 'سلام' FROM conversations",
        "INSERT INTO property_searches (id, conversation_id, criteria, asked, shown_ids, version) "
        "SELECT gen_random_uuid(), id, '{\"transaction\": \"sale\"}', '[]', '[]', 3 FROM conversations",
        "INSERT INTO telegram_updates (update_id, status) VALUES (1, 'done')",
        "INSERT INTO knowledge_documents (id, title, source_type, content, content_hash) "
        "VALUES (gen_random_uuid(), 'd', 'faq', 'c', 'h')",
    )
    before = snapshot()
    assert all(before)

    alembic("upgrade", "head")
    assert snapshot() == before
    assert sql("SELECT visibility FROM knowledge_documents")[0][0][0] == "internal"
    alembic("check")  # models and migrations agree

    alembic("downgrade", "0002")
    assert snapshot() == before
    alembic("upgrade", "head")
    assert snapshot() == before
