from datetime import datetime
from typing import Annotated

from pydantic import (
    AfterValidator,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)

# bcrypt raises ValueError for anything longer than 72 bytes.
BCRYPT_MAX_BYTES = 72


def strip_whitespace(value: object) -> object:
    return value.strip() if isinstance(value, str) else value


def normalize_email(value: object) -> object:
    return value.strip().lower() if isinstance(value, str) else value


def check_bcrypt_limit(value: str) -> str:
    if len(value.encode("utf-8")) > BCRYPT_MAX_BYTES:
        raise ValueError(f"Password must not exceed {BCRYPT_MAX_BYTES} UTF-8 bytes")
    return value


FullName = Annotated[str, Field(min_length=2, max_length=120), BeforeValidator(strip_whitespace)]
Email = Annotated[EmailStr, BeforeValidator(normalize_email)]
Password = Annotated[str, Field(min_length=8), AfterValidator(check_bcrypt_limit)]


class RegisterRequest(BaseModel):
    fullName: FullName
    email: Email
    password: Password


class LoginRequest(BaseModel):
    email: Email
    password: Password


class UpdateProfileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fullName: FullName | None = None
    email: Email | None = None

    @model_validator(mode="after")
    def require_a_field(self) -> "UpdateProfileRequest":
        if self.fullName is None and self.email is None:
            raise ValueError("Provide at least one of fullName or email")
        return self


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    userId: int
    fullName: str
    email: str
    createdAt: datetime


class AuthResponse(BaseModel):
    accessToken: str
    tokenType: str = "bearer"
    user: UserResponse
