"""
config.py

Centralized application configuration.

All environment-dependent values (secrets, API keys, database URL, file
upload limits, JWT settings, etc.) are loaded here via pydantic-settings.
Never hardcode secrets elsewhere in the codebase -- always import `settings`
from this module.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application-wide settings, loaded from environment variables / .env file."""

    # --- General ---
    APP_NAME: str = "AI Resume Analyzer"
    ENVIRONMENT: str = "development"  # development | production
    DEBUG: bool = True

    # --- Security / JWT ---
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_TO_A_RANDOM_64_CHAR_STRING"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # --- Database ---
    DATABASE_URL: str = "sqlite:///./resume_analyzer.db"

    # --- Gemini AI ---
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # --- File Upload ---
    UPLOAD_DIR: Path = Path("uploads")
    REPORT_DIR: Path = Path("reports")
    MAX_UPLOAD_SIZE_MB: int = 5
    ALLOWED_EXTENSIONS: tuple[str, ...] = (".pdf", ".docx")

    # --- CORS ---
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
    ]

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """
    Return a cached singleton instance of Settings.

    Using lru_cache avoids re-reading/parsing the .env file on every
    import, while still allowing settings to be swapped out in tests
    via dependency overrides if needed.
    """
    settings = Settings()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    settings.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    return settings


settings = get_settings()
