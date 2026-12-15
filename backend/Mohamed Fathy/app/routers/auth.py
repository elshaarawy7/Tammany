from fastapi import APIRouter, status
from sqlalchemy.exc import IntegrityError

from app.core.error_handler import email_exists_error, invalid_credentials_error
from app.core.security import (
    CurrentUser,
    generateJWT,
    hashPasswordBcrypt,
    verifyPasswordBcrypt,
)
from app.db.database import SessionDep
from app.db.user_repository import checkEmailExists, findUserByEmail, insertUserRecord
from app.models.user import User
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse

router = APIRouter(prefix="/auth", tags=["Auth"])


def auth_response(user: User) -> AuthResponse:
    return AuthResponse(
        accessToken=generateJWT(user.userId, user.email),
        user=UserResponse.model_validate(user),
    )


# Endpoints stay sync on purpose: bcrypt and SQLite block, and FastAPI runs sync
# endpoints in a threadpool instead of on the event loop.
@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(request: RegisterRequest, db: SessionDep) -> AuthResponse:
    if checkEmailExists(db, request.email):
        raise email_exists_error()

    password_hash = hashPasswordBcrypt(request.password)
    try:
        user = insertUserRecord(
            db, full_name=request.fullName, email=request.email, password_hash=password_hash
        )
    except IntegrityError as exc:
        # Two simultaneous signups can both pass the check above.
        db.rollback()
        raise email_exists_error() from exc
    return auth_response(user)


@router.post("/login")
def login(request: LoginRequest, db: SessionDep) -> AuthResponse:
    user = findUserByEmail(db, request.email)
    if user is None or not verifyPasswordBcrypt(request.password, user.passwordHash):
        raise invalid_credentials_error()
    return auth_response(user)


@router.get("/me")
def read_current_user(current_user: CurrentUser) -> UserResponse:
    return UserResponse.model_validate(current_user)
