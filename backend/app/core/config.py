"""Application configuration loaded from environment variables."""

from pathlib import Path

from pydantic_settings import BaseSettings

_BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Central configuration for the PharmaLead AI backend."""

    # General
    APP_NAME: str = "PharmaLead AI"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "postgresql://pharmalead:pharmalead@localhost:5432/pharmalead"

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # JWT / Auth
    SECRET_KEY: str = "CHANGE-ME-IN-PRODUCTION"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # Optional local NLP models. Leave unset to use deterministic extraction
    # and fuzzy matching without downloading models at startup.
    NLP_SPACY_MODEL: str | None = None
    NLP_SENTENCE_TRANSFORMER_MODEL: str | None = None

    # GenAI — optional at startup; copilot requests fail clearly if unset.
    OPENAI_API_KEY: str | None = None
    OPENAI_BASE_URL: str | None = None
    OPENAI_MODEL: str = "gpt-4o"

    # Google Gemini (OpenAI-compatible endpoint; used when OPENAI_API_KEY is unset)
    GEMINI_API_KEY: str | None = None
    GEMINI_MODEL: str = "gemini-3.1-flash-lite"

    model_config = {
        "env_file": (str(_BACKEND_DIR / ".env"), ".env"),
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
