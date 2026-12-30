"""Environment-based configuration. No secrets or provider keys are hardcoded."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "EstatePilot AI"
    environment: Literal["development", "test", "production"] = "development"
    api_v1_prefix: str = "/api/v1"

    # Core (required - there are intentionally no defaults for secrets)
    database_url: str
    secret_key: SecretStr
    cors_origins: str = ""

    # Auth
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    # Business defaults
    default_currency: str = "IRT"  # Toman; use "IRR" if the agency records Rials
    timezone: str = "Asia/Tehran"

    # AI providers (provider abstraction - see app/integrations/llm and /embeddings)
    llm_provider: Literal["none", "openai_compatible"] = "none"
    llm_base_url: str | None = None
    llm_api_key: SecretStr | None = None
    llm_model: str | None = None
    embedding_provider: Literal["none", "openai_compatible"] = "none"
    embedding_base_url: str | None = None
    embedding_api_key: SecretStr | None = None
    embedding_model: str | None = None
    embedding_dim: int = 1536
    llm_timeout_seconds: float = Field(default=60, gt=0, le=600)  # one attempt
    llm_max_attempts: int = Field(default=2, ge=1, le=5)
    rag_min_similarity: float = Field(default=0.0, ge=0, le=1)
    # Send knowledge-agent runs that retrieved nothing to a person.
    rag_require_context: bool = False

    # Telegram
    telegram_bot_token: SecretStr | None = None
    telegram_webhook_secret: SecretStr | None = None
    telegram_webhook_url: str | None = None
    telegram_staff_chat_id: int | None = None
    manager_telegram_id: int | None = Field(default=None, gt=0)

    # n8n
    n8n_base_url: str | None = None
    n8n_webhook_secret: SecretStr | None = None
    n8n_inbound_token: SecretStr | None = None

    # Storage
    storage_backend: Literal["local"] = "local"
    media_root: str = "./media"

    # Bootstrap (used only by scripts/seed.py)
    first_admin_email: str | None = None
    first_admin_password: SecretStr | None = None

    @field_validator("secret_key")
    @classmethod
    def _secret_long_enough(cls, v: SecretStr) -> SecretStr:
        if len(v.get_secret_value()) < 32:
            raise ValueError("SECRET_KEY must be at least 32 characters")
        return v

    @field_validator(
        "llm_base_url", "llm_model", "embedding_base_url", "embedding_model",
        "telegram_webhook_url", "n8n_base_url", "first_admin_email",
        "llm_api_key", "embedding_api_key", "telegram_bot_token", "telegram_webhook_secret",
        "n8n_webhook_secret", "n8n_inbound_token", "first_admin_password", "telegram_staff_chat_id", "manager_telegram_id",
        mode="before",
    )
    @classmethod
    def _empty_to_none(cls, v):
        # docker-compose passes unset optional variables as empty strings.
        return None if isinstance(v, str) and v.strip() == "" else v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def telegram_configured(self) -> bool:
        return self.telegram_bot_token is not None


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
