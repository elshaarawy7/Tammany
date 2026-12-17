from datetime import datetime, timezone
import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chat import ChatConversation, ChatMessageRecord


def create_conversation(
    db: Session,
    *,
    user_id: int | None,
    guest_session_id: str | None,
    title: str,
    language: str,
) -> ChatConversation:
    convo = ChatConversation(
        userId=user_id,
        guestSessionId=None if user_id is not None else guest_session_id,
        title=title[:140],
        language=language,
    )
    db.add(convo)
    db.commit()
    db.refresh(convo)
    return convo


def find_conversation_by_id(db: Session, conversation_id: str) -> ChatConversation | None:
    return db.get(ChatConversation, conversation_id)


def list_conversations_for_actor(
    db: Session,
    *,
    user_id: int | None,
    guest_session_id: str | None,
    limit: int = 30,
) -> list[ChatConversation]:
    if user_id is not None:
        stmt = (
            select(ChatConversation)
            .where(ChatConversation.userId == user_id)
            .order_by(ChatConversation.updatedAt.desc())
            .limit(limit)
        )
        return list(db.scalars(stmt).all())

    if guest_session_id:
        stmt = (
            select(ChatConversation)
            .where(
                ChatConversation.userId.is_(None),
                ChatConversation.guestSessionId == guest_session_id,
            )
            .order_by(ChatConversation.updatedAt.desc())
            .limit(limit)
        )
        return list(db.scalars(stmt).all())

    return []


def can_actor_access_conversation(
    conversation: ChatConversation,
    *,
    user_id: int | None,
    guest_session_id: str | None,
) -> bool:
    if conversation.userId is not None:
        return user_id is not None and conversation.userId == user_id
    if conversation.guestSessionId is not None:
        return guest_session_id is not None and conversation.guestSessionId == guest_session_id
    return False


def add_message(
    db: Session,
    *,
    conversation: ChatConversation,
    role: str,
    content: str,
    language: str,
    urgency_level: str = "routine",
    insufficient_evidence: bool = False,
    citations: list[dict[str, Any]] | None = None,
    model_used: str | None = None,
    latency_ms: int | None = None,
) -> ChatMessageRecord:
    record = ChatMessageRecord(
        conversationId=conversation.conversationId,
        role=role,
        content=content,
        language=language,
        urgencyLevel=urgency_level,
        insufficientEvidence=insufficient_evidence,
        citationsJson=json.dumps(citations or [], ensure_ascii=False),
        modelUsed=model_used,
        latencyMs=latency_ms,
    )
    conversation.updatedAt = datetime.now(timezone.utc)
    conversation.language = language
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_conversation_messages(
    db: Session,
    conversation_id: str,
    *,
    limit: int | None = None,
) -> list[ChatMessageRecord]:
    stmt = (
        select(ChatMessageRecord)
        .where(ChatMessageRecord.conversationId == conversation_id)
        .order_by(ChatMessageRecord.messageId.asc())
    )
    rows = list(db.scalars(stmt).all())
    if limit is not None and len(rows) > limit:
        return rows[-limit:]
    return rows


def delete_conversation(db: Session, conversation: ChatConversation) -> None:
    db.delete(conversation)
    db.commit()
