import time
from typing import Annotated

import bcrypt
import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.core.error_handler import session_expired_error
from app.db.database import SessionDep
from app.db.user_repository import findUserById
from app.models.user import User

# auto_error=False so a missing token becomes our standardized 401 instead of FastAPI's 403.
bearer_scheme = HTTPBearer(auto_error=False)


def hashPasswordBcrypt(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verifyPasswordBcrypt(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        # bcrypt raises for passwords over 72 bytes or a malformed hash; both are a failed match.
        return False


def generateJWT(user_id: int, email: str) -> str:
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + settings.JWT_EXPIRE_MINUTES * 60,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def verifyJWTToken(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise session_expired_error() from exc

    # PyJWT only checks that sub is a string; it also has to be a user id.
    if not payload["sub"].isdecimal():
        raise session_expired_error()
    return payload


def verifyUserSession(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: SessionDep,
) -> User:
    if credentials is None:
        raise session_expired_error()
    payload = verifyJWTToken(credentials.credentials)
    user = findUserById(db, int(payload["sub"]))
    if user is None:
        raise session_expired_error()
    return user


CurrentUser = Annotated[User, Depends(verifyUserSession)]
