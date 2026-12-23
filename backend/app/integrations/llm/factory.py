from app.core.config import get_settings
from app.integrations.llm.base import LLMProvider, ProviderNotConfigured, UnconfiguredLLM
from app.integrations.llm.openai_compatible import OpenAICompatibleLLM


def get_llm_provider() -> LLMProvider:
    s = get_settings()
    if s.llm_provider == "none":
        return UnconfiguredLLM("No LLM provider configured (set LLM_PROVIDER)")
    if not (s.llm_base_url and s.llm_api_key and s.llm_model):
        raise ProviderNotConfigured("LLM_BASE_URL, LLM_API_KEY and LLM_MODEL are required")
    return OpenAICompatibleLLM(s.llm_base_url, s.llm_api_key.get_secret_value(), s.llm_model)
