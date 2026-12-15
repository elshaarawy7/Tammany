from fastapi import APIRouter
from sqlalchemy.exc import IntegrityError

from app.core.error_handler import email_exists_error
from app.core.security import CurrentUser
from app.db.database import SessionDep
from app.db.user_repository import checkEmailExists, updateUserRecord
from app.schemas.auth import UpdateProfileRequest, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.patch("/me")
def update_profile(
    request: UpdateProfileRequest, current_user: CurrentUser, db: SessionDep
) -> UserResponse:
    if request.email is not None and request.email != current_user.email:
        if checkEmailExists(db, request.email):
            raise email_exists_error()

    try:
        user = updateUserRecord(db, current_user, full_name=request.fullName, email=request.email)
    except IntegrityError as exc:
        db.rollback()
        raise email_exists_error() from exc
    return UserResponse.model_validate(user)
