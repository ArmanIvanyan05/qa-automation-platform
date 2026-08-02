from functools import lru_cache

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AQC_", env_file=".env", extra="ignore")

    app_name: str = "API Quality Control Platform"
    environment: str = "development"
    secret_key: str = Field(default="development-only-secret-change-me-12345", min_length=32)
    database_url: str = "sqlite:///./aqc.db"
    cors_origins: list[str] = Field(default_factory=list)
    allow_private_targets: bool = False
    access_token_minutes: int = Field(default=15, ge=1, le=1440)
    refresh_token_days: int = Field(default=7, ge=1, le=90)
    max_upload_bytes: int = Field(default=2 * 1024 * 1024, ge=1024, le=10 * 1024 * 1024)
    execution_timeout_seconds: int = Field(default=30, ge=1, le=300)
    response_time_limit_ms: int = Field(default=3000, ge=100, le=60000)

    @model_validator(mode="after")
    def reject_default_in_production(self) -> "Settings":
        if self.environment == "production" and self.secret_key.startswith("development-only"):
            raise ValueError("AQC_SECRET_KEY must be replaced in production")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
