from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.config import settings


class CitationSchema(BaseModel):
    index: int
    docId: str
    title: str
    section: str
    sourceOrg: str
    url: str
    language: str
    snippet: str
    score: float


class ChatMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=settings.CHAT_MAX_MESSAGE_LENGTH)
    conversationId: str | None = Field(default=None, max_length=36)
    sessionId: str | None = Field(default=None, min_length=8, max_length=64)
    languageHint: Literal["ar", "en"] | None = None

    @field_validator("message")
    @classmethod
    def validate_non_blank_message(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty or whitespace only.")
        return cleaned


class ChatMessageResponse(BaseModel):
    conversationId: str
    sessionId: str | None = None
    messageId: int
    answer: str
    language: Literal["ar", "en"]
    isEgyptianDialect: bool
    urgencyLevel: Literal["routine", "caution", "emergency"]
    insufficientEvidence: bool
    needsClarification: bool
    citations: list[CitationSchema]
    modelUsed: str
    providerUsed: str
    latencyMs: int
    createdAt: datetime


class ChatMessageItemSchema(BaseModel):
    messageId: int
    role: Literal["user", "assistant"]
    content: str
    language: str
    urgencyLevel: str
    insufficientEvidence: bool
    citations: list[CitationSchema]
    modelUsed: str | None = None
    latencyMs: int | None = None
    createdAt: datetime


class ConversationSummarySchema(BaseModel):
    conversationId: str
    title: str
    language: str
    createdAt: datetime
    updatedAt: datetime


class ConversationDetailSchema(BaseModel):
    conversationId: str
    title: str
    language: str
    createdAt: datetime
    updatedAt: datetime
    messages: list[ChatMessageItemSchema]


class ChatStatusResponse(BaseModel):
    status: str
    ragReady: bool
    indexedChunks: int
    aiProvider: str
    chatModel: str
    aiConfigured: bool = True
    embeddingProvider: str
    embeddingModel: str
    vectorStoreMode: str = "local_qdrant"
    similarityThreshold: float
    requireAuth: bool
