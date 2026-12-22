import os
import secrets

# Test configuration must exist before the app is imported. The key is random per run.
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "")
os.environ.update(
    ENVIRONMENT="test",
    SECRET_KEY=secrets.token_urlsafe(48),
    DATABASE_URL=TEST_DATABASE_URL or "postgresql+asyncpg://nobody@127.0.0.1:1/none",
    LLM_PROVIDER="none",
    EMBEDDING_PROVIDER="none",
    EMBEDDING_DIM="1536",
    TELEGRAM_BOT_TOKEN="",
    TELEGRAM_WEBHOOK_SECRET="",
    N8N_INBOUND_TOKEN="",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402


@pytest.fixture
def client():
    with TestClient(create_app()) as test_client:
        yield test_client
