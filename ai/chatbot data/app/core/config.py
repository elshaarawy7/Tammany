from pathlib import Path
from typing import Any, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent

LOCAL_DEV_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:8080",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
    "http://127.0.0.1:8080",
]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    @field_validator("GEMINI_CHAT_MODEL", mode="before")
    @classmethod
    def normalize_gemini_chat_model(cls, value: Any) -> Any:
        if isinstance(value, str):
            model = value.strip()
            if model.casefold() == "gemini-3.8-flash":
                return "gemini-2.5-flash"
            return model
        return value

    DATABASE_URL: str = "sqlite:///./medical_ai.db"
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    CORS_ORIGINS: list[str] = LOCAL_DEV_ORIGINS

    # Medical AI & Embedding Provider Configuration
    AI_PROVIDER: Literal["ollama", "gemini", "openai_compatible"] = "ollama"
    EMBEDDING_PROVIDER: Literal["ollama", "gemini", "openai_compatible"] = "ollama"

    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_CHAT_MODEL: str = "gemma3:4b"
    OLLAMA_EMBED_MODEL: str = "bge-m3"
    OLLAMA_TIMEOUT_SECONDS: float = Field(default=180.0, gt=0)

    GEMINI_API_KEY: str | None = None
    GEMINI_CHAT_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBED_MODEL: str = "gemini-embedding-2"

    OPENAI_API_KEY: str | None = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBED_MODEL: str = "text-embedding-3-small"

    # Vector Database (Qdrant)
    QDRANT_PATH: str = str(BASE_DIR / "data" / "qdrant_db")
    QDRANT_URL: str | None = None
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION: str = "tammany_medical_kb"

    # RAG Retrieval & Context Budgets
    RAG_TOP_K: int = Field(default=4, ge=1, le=20)
    RAG_FETCH_K: int = Field(default=15, ge=1, le=50)
    RAG_SIMILARITY_THRESHOLD: float = Field(default=0.48, ge=0.0, le=1.0)
    RAG_HYBRID_ALPHA: float = Field(default=0.70, ge=0.0, le=1.0)
    RAG_MAX_CONTEXT_CHARS: int = Field(default=4500, ge=500, le=32000)
    CHAT_HISTORY_LIMIT: int = Field(default=8, ge=0, le=30)

    # Index data/medical_kb/documents.jsonl in the background on startup.
    # Idempotent: unchanged documents are skipped. Used for hosted deployments (e.g. Railway).
    AUTO_INGEST_ON_STARTUP: bool = False

    # Chat Security & Limits
    CHAT_REQUIRE_AUTH: bool = False
    CHAT_RATE_LIMIT_PER_MINUTE: int = Field(default=30, ge=1, le=1000)
    CHAT_MAX_MESSAGE_LENGTH: int = Field(default=1500, ge=50, le=10000)


settings = Settings()
