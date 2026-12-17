from datetime import datetime, timezone
import uuid

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base, UTCDateTime


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class ChatConversation(Base):
    __tablename__ = "chat_conversations"

    conversationId: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    userId: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    guestSessionId: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    title: Mapped[str] = mapped_column(String(140), nullable=False, default="New Consultation")
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="ar")
    createdAt: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=_utc_now)
    updatedAt: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=_utc_now, onupdate=_utc_now)

    messages: Mapped[list["ChatMessageRecord"]] = relationship(
        "ChatMessageRecord",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="ChatMessageRecord.messageId.asc()",
    )


class ChatMessageRecord(Base):
    __tablename__ = "chat_messages"

    messageId: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversationId: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("chat_conversations.conversationId", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)  # "user" | "assistant"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(8), nullable=False, default="ar")
    urgencyLevel: Mapped[str] = mapped_column(String(16), nullable=False, default="routine")
    insufficientEvidence: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    citationsJson: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    modelUsed: Mapped[str | None] = mapped_column(String(100), nullable=True)
    latencyMs: Mapped[int | None] = mapped_column(Integer, nullable=True)
    createdAt: Mapped[datetime] = mapped_column(UTCDateTime, nullable=False, default=_utc_now)

    conversation: Mapped[ChatConversation] = relationship("ChatConversation", back_populates="messages")
