from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg2://learnit:learnit@localhost:5432/learnit"
    secret_key: str = "change-me-in-production-learn-it-secret"
    access_token_expire_minutes: int = 1440
    algorithm: str = "HS256"
    media_root: str = "./media"
    certificates_root: str = "./certificates"
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    max_upload_size_bytes: int = 200 * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
