from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import User


def checkEmailExists(db: Session, email: str) -> bool:
    stmt = select(User.userId).where(User.email == email)
    return db.scalar(stmt) is not None


def insertUserRecord(db: Session, full_name: str, email: str, password_hash: str) -> User:
    user = User(fullName=full_name, email=email, passwordHash=password_hash)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def findUserByEmail(db: Session, email: str) -> User | None:
    stmt = select(User).where(User.email == email)
    return db.scalar(stmt)


def findUserById(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def updateUserRecord(
    db: Session,
    user: User,
    full_name: str | None = None,
    email: str | None = None,
) -> User:
    if full_name is not None:
        user.fullName = full_name
    if email is not None:
        user.email = email
    db.commit()
    db.refresh(user)
    return user
