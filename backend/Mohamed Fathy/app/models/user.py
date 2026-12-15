from datetime import datetime, timezone

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base, UTCDateTime


class User(Base):
    __tablename__ = "users"

    userId: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    fullName: Mapped[str] = mapped_column(String(120), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    passwordHash: Mapped[str] = mapped_column(String(255), nullable=False)
    createdAt: Mapped[datetime] = mapped_column(
        UTCDateTime, nullable=False, default=datetime.now(timezone.utc)
    )

    def __repr__(self) -> str:
        return f"<User userId={self.userId} email={self.email!r}>"
