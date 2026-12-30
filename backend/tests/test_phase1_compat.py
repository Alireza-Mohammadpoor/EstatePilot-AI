"""Phase 1 must not change how the live assistant behaves by default."""

from agentcore.errors import ProviderError
from agentcore.llm import LLMResponse
from agentcore.providers.openai_compatible import OpenAICompatibleLLM

from app.core.config import Settings, get_settings
from app.integrations.llm.factory import get_llm_provider
from app.modules.assistant import presenter, service
from tests.test_telegram_assistant import pytestmark, texts, world  # noqa: F401 - shared fixture


def test_new_settings_keep_the_previous_behaviour_by_default():
    defaults = {name: field.default for name, field in Settings.model_fields.items()}
    assert defaults["llm_timeout_seconds"] == 60  # the provider's earlier HTTP timeout
    assert defaults["llm_max_attempts"] == 2
    assert defaults["rag_require_context"] is False


def test_a_transient_provider_error_is_retried_through_the_real_factory(world, monkeypatch):  # noqa: F811
    calls = []

    async def flaky(self, messages, *, json_mode=False):
        calls.append(1)
        if len(calls) == 1:
            raise ProviderError("503", retryable=True)
        content = '{"answer": "-", "confidence": 0.9, "updates": {"transaction": "sale"}}'
        return LLMResponse(content, "fake")

    settings = get_settings()
    for name, value in (("llm_provider", "openai_compatible"), ("llm_base_url", "http://llm.invalid/v1"),
                        ("llm_model", "m")):
        monkeypatch.setattr(settings, name, value)
    from pydantic import SecretStr

    monkeypatch.setattr(settings, "llm_api_key", SecretStr("not-a-real-key"))
    monkeypatch.setattr(OpenAICompatibleLLM, "generate", flaky)
    monkeypatch.setattr(service, "get_llm_provider", get_llm_provider)

    assert presenter.QUESTIONS["location"] in texts(world.send("می‌خوام خونه بخرم"))
    assert len(calls) == 2
