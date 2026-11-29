from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

TelegramMode = Literal["polling", "webhook", "disabled"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    environment: str = "development"
    database_url: str
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    telegram_bot_token: str | None = None
    telegram_bot_username: str | None = None
    telegram_mode: TelegramMode = "disabled"
    telegram_webhook_secret: str | None = None
    telegram_webhook_url: str | None = None

    nlp_model_path: str = "ml/artifacts/category_classifier.joblib"

    gemini_api_key: str | None = None
    gemini_model: str = "gemini-3.1-flash-lite"
    gemini_timeout_seconds: int = 10

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        url = make_url(value)
        if url.drivername in {"postgres", "postgresql"}:
            url = url.set(drivername="postgresql+psycopg2")
        if (
            url.drivername.startswith("postgresql")
            and url.host
            and (url.host.endswith(".supabase.com") or url.host.endswith(".supabase.co"))
            and "sslmode" not in url.query
        ):
            query = dict(url.query)
            query["sslmode"] = "require"
            url = url.set(query=query)
        return url.render_as_string(hide_password=False)

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, value: str) -> str:
        if len(value) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters")
        return value

    @field_validator("access_token_expire_minutes")
    @classmethod
    def validate_token_expiry(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be positive")
        return value

    @field_validator(
        "telegram_bot_token",
        "telegram_bot_username",
        "telegram_webhook_secret",
        "telegram_webhook_url",
        "gemini_api_key",
        mode="before",
    )
    @classmethod
    def empty_str_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("telegram_mode", mode="before")
    @classmethod
    def normalize_telegram_mode(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip().lower()
            return normalized or "disabled"
        return value

    @field_validator("gemini_timeout_seconds")
    @classmethod
    def validate_gemini_timeout(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("GEMINI_TIMEOUT_SECONDS must be positive")
        return value

    @model_validator(mode="after")
    def validate_production_telegram(self) -> "Settings":
        if not self.is_production:
            return self
        if self.telegram_mode == "webhook":
            if not (self.telegram_bot_token and self.telegram_webhook_secret):
                raise ValueError(
                    "Production webhook mode requires TELEGRAM_BOT_TOKEN and "
                    "TELEGRAM_WEBHOOK_SECRET"
                )
            if not self.telegram_webhook_url:
                raise ValueError("Production webhook mode requires TELEGRAM_WEBHOOK_URL")
            parsed_webhook_url = urlparse(self.telegram_webhook_url)
            if parsed_webhook_url.scheme != "https" or not parsed_webhook_url.netloc:
                raise ValueError("TELEGRAM_WEBHOOK_URL must be an absolute HTTPS URL")
        if self.telegram_mode == "polling" and not self.telegram_bot_token:
            raise ValueError("Production polling mode requires TELEGRAM_BOT_TOKEN")
        return self

    @property
    def is_production(self) -> bool:
        return self.environment.strip().lower() not in {
            "development",
            "local",
            "test",
            "testing",
            "dev",
        }

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key and self.gemini_model.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def effective_telegram_mode(self) -> TelegramMode:
        if not self.telegram_bot_token:
            return "disabled"
        return self.telegram_mode


@lru_cache
def get_settings() -> Settings:
    return Settings()
