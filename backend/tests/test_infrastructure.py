"""Static checks that keep Docker, environment and settings files consistent.

Repository-level files are not inside the backend image, so those checks skip there.
"""

import re
from pathlib import Path

import pytest
import yaml

from app.core.config import Settings
from scripts.seed import check_admin_credentials

ROOT = Path(__file__).resolve().parents[2]
needs_repo = pytest.mark.skipif(not (ROOT / "docker-compose.yml").exists(), reason="repository root not available")


def compose() -> dict:
    return yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))


@needs_repo
def test_compose_backend_variables_are_known_settings():
    known = {name.upper() for name in Settings.model_fields} | {"WATCHFILES_FORCE_POLLING"}
    assert set(compose()["services"]["backend"]["environment"]) <= known


@needs_repo
def test_env_example_documents_every_compose_variable():
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    used = set(re.findall(r"(?<!\$)\$\{([A-Z0-9_]+)", text))
    documented = set(re.findall(r"^([A-Z0-9_]+)=", (ROOT / ".env.example").read_text(encoding="utf-8"), re.M))
    assert used <= documented, used - documented


@needs_repo
def test_published_ports_are_local_only():
    for name, service in compose()["services"].items():
        for port in service.get("ports", []):
            assert str(port).startswith("127.0.0.1:"), f"{name} exposes {port}"


@needs_repo
def test_database_health_check_uses_tcp():
    assert "-h 127.0.0.1" in compose()["services"]["db"]["healthcheck"]["test"][1]


@needs_repo
def test_secrets_are_ignored_and_template_is_blank():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert {".env", ".env.*", "!.env.example"} <= set(ignored)
    template = (ROOT / ".env.example").read_text(encoding="utf-8")
    for name in ("POSTGRES_PASSWORD", "SECRET_KEY", "TELEGRAM_BOT_TOKEN", "LLM_API_KEY", "FIRST_ADMIN_PASSWORD"):
        assert re.search(rf"^{name}=$", template, re.M), name


@pytest.mark.parametrize("email", ["admin@office.local", "admin@localhost", "not-an-email"])
def test_seed_rejects_emails_that_cannot_log_in(email):
    with pytest.raises(SystemExit):
        check_admin_credentials(email, "long-enough-password")


@pytest.mark.parametrize("password", ["short", "ر" * 40])
def test_seed_rejects_unusable_passwords(password):
    with pytest.raises(SystemExit):
        check_admin_credentials("admin@agency.ir", password)
