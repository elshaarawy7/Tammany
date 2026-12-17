from dataclasses import dataclass
from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.core.error_handler import session_expired_error

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthenticatedActor:
    userId: int
    email: str | None = None


def verifyJWTToken(token: str) -> dict:
    secret = settings.JWT_SECRET_KEY.strip()
    if len(secret) < 32:
        raise session_expired_error()
    try:
        payload = jwt.decode(
            token,
            secret,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise session_expired_error() from exc

    sub = payload.get("sub")
    if not isinstance(sub, str) or not sub.isdecimal():
        raise session_expired_error()
    return payload


def verifyOptionalUserSession(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthenticatedActor | None:
    """Authenticate Bearer JWT when supplied; reject invalid headers; optionally require auth."""
    raw_auth = request.headers.get("authorization")
    if raw_auth is not None:
        if credentials is None:
            raise session_expired_error()
        payload = verifyJWTToken(credentials.credentials)
        return AuthenticatedActor(
            userId=int(payload["sub"]),
            email=payload.get("email"),
        )

    if settings.CHAT_REQUIRE_AUTH:
        raise session_expired_error()
    return None


OptionalCurrentUser = Annotated[AuthenticatedActor | None, Depends(verifyOptionalUserSession)]
