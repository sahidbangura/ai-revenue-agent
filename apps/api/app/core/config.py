"""Centralized application configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: Literal["development", "test", "staging", "production"] = "development"
    app_name: str = "revenue-agent-platform"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    secret_key: str = Field(default="change-me-in-production")

    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5433/revenue_agent"
    )
    # Integration tests only — never used as a fallback for DATABASE_URL.
    test_database_url: str | None = Field(default=None)
    redis_url: str = Field(default="redis://localhost:6379/0")

    cors_origins: str = Field(default="http://localhost:3000")
    trusted_hosts: str = Field(default="localhost,127.0.0.1")
    max_request_body_bytes: int = Field(default=1_048_576)

    correlation_id_header: str = "X-Correlation-Id"

    jwt_secret: str = Field(default="change-me-jwt-secret")
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 14

    access_cookie_name: str = "rap_access"
    refresh_cookie_name: str = "rap_refresh"
    csrf_cookie_name: str = "rap_csrf"
    cookie_secure: bool = False
    cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    cookie_domain: str | None = None

    login_rate_limit_attempts: int = 5
    login_rate_limit_window_seconds: int = 900

    ai_provider: Literal["mock", "bedrock", "openai"] = "mock"
    sms_provider: Literal["mock", "twilio"] = "mock"

    @field_validator("secret_key")
    @classmethod
    def validate_secret_key(cls, value: str, info: ValidationInfo) -> str:
        if info.data.get("app_env") == "production" and value == "change-me-in-production":
            raise ValueError("SECRET_KEY must be set in production")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def trusted_host_list(self) -> list[str]:
        return [host.strip() for host in self.trusted_hosts.split(",") if host.strip()]

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def is_test(self) -> bool:
        return self.app_env == "test"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
