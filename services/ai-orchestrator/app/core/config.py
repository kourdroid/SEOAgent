import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATAFORSEO_LOGIN: str = ""
    DATAFORSEO_PASSWORD: str = ""
    REDIS_URL: str = "redis://localhost:6379/0"
    QDRANT_URL: str = "http://localhost:6333"
    DATABASE_URL: str = "postgresql+psycopg2://seo_user:seo_pass@localhost:5433/seo_db"

    model_config = SettingsConfigDict(env_file="../../infra/.env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()
