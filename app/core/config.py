import secrets
from typing import Literal
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)

    project_name: str = "智慧园区工单与设施巡检系统 MVP"
    version: str = "0.1.0"
    api_v1_str: str = "/api/v1"

    secret_key: str = Field(default_factory=lambda: secrets.token_urlsafe(32))
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    database_url: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/smart_park_mvp"
    )

    environment: Literal["development", "production"] = "development"


settings = Settings()
