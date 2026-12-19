import json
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


def normalize_database_url(raw_url: str) -> str:
    """Normalize PostgreSQL URLs for SQLAlchemy + psycopg v3 while preserving SQLite URLs."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    APP_ENV: Literal["development", "production", "test"] = "development"
    DATABASE_URL: str = "sqlite:///./medical_ai.db"
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    CORS_ORIGINS: list[str] = LOCAL_DEV_ORIGINS
    CORS_ORIGIN_REGEX: str | None = None

    # Medical AI & Embedding Provider Configuration
    AI_PROVIDER: Literal["gemini", "ollama", "openai_compatible"] = "gemini"
    EMBEDDING_PROVIDER: Literal["bge_m3_onnx", "huggingface", "ollama", "gemini", "openai_compatible"] = (
        "bge_m3_onnx"
    )

    # Google Gemini API (Official google-genai SDK)
    GEMINI_API_KEY: str | None = None
    GEMINI_CHAT_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBED_MODEL: str = "gemini-embedding-001"
    GEMINI_EMBED_DIMENSIONALITY: int | None = Field(default=None, ge=128, le=3072)
    GEMINI_THINKING_BUDGET: int | None = Field(default=None, ge=0, le=24576)
    GEMINI_TIMEOUT_SECONDS: float = Field(default=60.0, gt=0)

    # BGE-M3 ONNX & HuggingFace Inference (preserves 1024-d bge-m3 vector space without Ollama)
    BGE_M3_ONNX_REPO: str = "Xenova/bge-m3"
    BGE_M3_ONNX_FILE: str = "onnx/model_int8.onnx"
    BGE_M3_MAX_LENGTH: int = Field(default=512, ge=128, le=8192)
    HF_TOKEN: str | None = None
    HF_EMBED_MODEL: str = "BAAI/bge-m3"

    # Optional Ollama Fallback (local or remote)
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_CHAT_MODEL: str = "gemma3:4b"
    OLLAMA_EMBED_MODEL: str = "bge-m3"
    OLLAMA_TIMEOUT_SECONDS: float = Field(default=180.0, gt=0)

    # Optional OpenAI / Groq / OpenRouter Compatible Endpoint
    OPENAI_API_KEY: str | None = None
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_CHAT_MODEL: str = "gpt-4o-mini"
    OPENAI_EMBED_MODEL: str = "text-embedding-3-small"

    # Vector Database (Qdrant Cloud via QDRANT_URL + QDRANT_API_KEY, or local QDRANT_PATH fallback)
    QDRANT_PATH: str = str(BASE_DIR / "data" / "qdrant_db")
    QDRANT_URL: str | None = None
    QDRANT_API_KEY: str | None = None
    QDRANT_COLLECTION: str = "tammany_medical_kb"
    QDRANT_TIMEOUT_SECONDS: float = Field(default=30.0, gt=0)

    # RAG Retrieval & Context Budgets
    RAG_TOP_K: int = Field(default=4, ge=1, le=20)
    RAG_FETCH_K: int = Field(default=15, ge=1, le=50)
    RAG_SIMILARITY_THRESHOLD: float = Field(default=0.48, ge=0.0, le=1.0)
    RAG_HYBRID_ALPHA: float = Field(default=0.70, ge=0.0, le=1.0)
    RAG_MAX_CONTEXT_CHARS: int = Field(default=4500, ge=500, le=32000)
    CHAT_HISTORY_LIMIT: int = Field(default=8, ge=0, le=30)

    # Optional startup background ingestion (false by default; idempotent when enabled on empty Volumes)
    AUTO_INGEST_ON_STARTUP: bool = False

    # Chat Security & Limits
    CHAT_REQUIRE_AUTH: bool = False
    CHAT_RATE_LIMIT_PER_MINUTE: int = Field(default=30, ge=1, le=1000)
    CHAT_MAX_MESSAGE_LENGTH: int = Field(default=1500, ge=50, le=10000)

    @field_validator("GEMINI_CHAT_MODEL", mode="before")
    @classmethod
    def normalize_gemini_chat_model(cls, value: Any) -> Any:
        if isinstance(value, str):
            model = value.strip()
            if model.casefold() == "gemini-3.8-flash":
                return "gemini-2.5-flash"
            return model
        return value

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            raw = value.strip()
            if not raw:
                return []
            if raw.startswith("["):
                parsed = json.loads(raw)
                return [str(item).strip() for item in parsed if str(item).strip()]
            return [item.strip() for item in raw.split(",") if item.strip()]
        if isinstance(value, (list, tuple, set)):
            return [str(item).strip() for item in value if str(item).strip()]
        return LOCAL_DEV_ORIGINS

    @field_validator(
        "QDRANT_URL",
        "QDRANT_API_KEY",
        "GEMINI_API_KEY",
        "HF_TOKEN",
        "OPENAI_API_KEY",
        "CORS_ORIGIN_REGEX",
        "GEMINI_EMBED_DIMENSIONALITY",
        "GEMINI_THINKING_BUDGET",
        mode="before",
    )
    @classmethod
    def empty_string_to_none(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value.strip() if isinstance(value, str) else value

    @property
    def sqlalchemy_database_url(self) -> str:
        return normalize_database_url(self.DATABASE_URL)


settings = Settings()
