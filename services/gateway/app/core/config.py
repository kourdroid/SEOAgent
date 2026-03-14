from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "SEO Audit Pipeline"
    VERSION: str = "0.1.0"
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str

    # Redis
    REDIS_URL: str

    # Security
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30   # F-02 audit fix: reduced from 1440 to 30 min
    
    # Refresh token encryption (Fernet key — generate with: Fernet.generate_key())
    ENCRYPTION_KEY: str = ""                # F-02: required for GSC token encryption at rest

    # Google OAuth2
    GOOGLE_CLIENT_ID: str = ""              # F-04: was missing entirely
    GOOGLE_CLIENT_SECRET: str = ""          # F-04: was missing entirely

    # Optional config
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(
        env_file="../../infra/.env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
