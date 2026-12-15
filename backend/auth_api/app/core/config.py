from pathlib import Path

from pydantic import Field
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

    DATABASE_URL: str = "sqlite:///./medical_system.db"
    # 32 is the shortest HS256 key PyJWT accepts without a weak-key warning.
    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = Field(default=1440, gt=0)
    # 4 to 31 is the range bcrypt accepts.
    BCRYPT_ROUNDS: int = Field(default=12, ge=4, le=31)
    CORS_ORIGINS: list[str] = LOCAL_DEV_ORIGINS


settings = Settings()
