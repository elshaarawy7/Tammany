from dataclasses import asdict
import json
import uuid

from fastapi import APIRouter, Depends, Header, Request, Response, status

from app.core.chat_logging import log_chat_event
from app.core.config import settings
from app.core.error_handler import ApiError
from app.core.rate_limit import chat_rate_limiter
from app.core.security import OptionalCurrentUser
from app.db.chat_repository import (
    add_message,
    can_actor_access_conversation,
    create_conversation,
    delete_conversation,
    find_conversation_by_id,
    get_conversation_messages,
    list_conversations_for_actor,
)
from app.db.database import SessionDep
from app.rag.llm import ChatTurn
from app.rag.pipeline import MedicalRagPipeline
from app.schemas.chat import (
    ChatMessageItemSchema,
    ChatMessageRequest,
    ChatMessageResponse,
    ChatStatusResponse,
    CitationSchema,
    ConversationDetailSchema,
    ConversationSummarySchema,
)

router = APIRouter(prefix="/chat", tags=["Medical AI Chat"])


def get_rag_pipeline(request: Request) -> MedicalRagPipeline:
    pipeline = getattr(request.app.state, "rag_pipeline", None)
    if pipeline is None:
        pipeline = MedicalRagPipeline(cfg=settings)
        request.app.state.rag_pipeline = pipeline
    return pipeline


def _resolve_actor_keys(
    current_user: OptionalCurrentUser,
    request: Request,
    x_chat_session_id: str | None = None,
    body_session_id: str | None = None,
) -> tuple[int | None, str | None, str]:
    user_id = current_user.userId if current_user is not None else None
    guest_session_id = body_session_id or x_chat_session_id
    if user_id is not None:
        rate_key = f"user:{user_id}"
    else:
        client_host = request.client.host if request.client else "unknown"
        rate_key = f"ip:{client_host}"
    return user_id, guest_session_id, rate_key


def _to_citation_schemas(raw_citations: list[dict]) -> list[CitationSchema]:
    schemas: list[CitationSchema] = []
    for c in raw_citations:
        schemas.append(
            CitationSchema(
                index=c["index"],
                docId=c.get("docId") or c.get("doc_id", ""),
                title=c["title"],
                section=c.get("section", ""),
                sourceOrg=c.get("sourceOrg") or c.get("source_org", ""),
                url=c["url"],
                language=c.get("language", "en"),
                snippet=c.get("snippet", ""),
                score=float(c.get("score", 0.0)),
            )
        )
    return schemas


@router.get("/status", response_model=ChatStatusResponse)
def chat_status(pipeline: MedicalRagPipeline = Depends(get_rag_pipeline)) -> ChatStatusResponse:
    chunks = pipeline.vector_store.count_chunks()
    provider = pipeline.llm.provider_name
    if provider == "gemini":
        ai_configured = bool(settings.GEMINI_API_KEY)
    elif provider == "openai_compatible":
        ai_configured = bool(settings.OPENAI_API_KEY)
    else:
        ai_configured = True

    return ChatStatusResponse(
        status="ok",
        ragReady=chunks > 0,
        indexedChunks=chunks,
        aiProvider=provider,
        chatModel=pipeline.llm.model_name,
        aiConfigured=ai_configured,
        embeddingProvider=settings.EMBEDDING_PROVIDER,
        embeddingModel=pipeline.embedder.model_name,
        vectorStoreMode=pipeline.vector_store.storage_mode,
        similarityThreshold=settings.RAG_SIMILARITY_THRESHOLD,
        requireAuth=settings.CHAT_REQUIRE_AUTH,
    )


@router.post("/message", response_model=ChatMessageResponse)
async def send_chat_message(
    payload: ChatMessageRequest,
    request: Request,
    current_user: OptionalCurrentUser,
    db: SessionDep,
    x_chat_session_id: str | None = Header(default=None),
    pipeline: MedicalRagPipeline = Depends(get_rag_pipeline),
) -> ChatMessageResponse:
    user_id, guest_session_id, rate_key = _resolve_actor_keys(
        current_user,
        request,
        x_chat_session_id=x_chat_session_id,
        body_session_id=payload.sessionId,
    )
    chat_rate_limiter.check(rate_key)

    if user_id is None and not guest_session_id:
        guest_session_id = str(uuid.uuid4())

    is_new_conversation = False
    if payload.conversationId:
        conversation = find_conversation_by_id(db, payload.conversationId)
        if conversation is None:
            raise ApiError(
                404,
                "CONVERSATION_NOT_FOUND",
                "The requested conversation does not exist.",
                "Start a new conversation and try again.",
            )
        if not can_actor_access_conversation(
            conversation, user_id=user_id, guest_session_id=guest_session_id
        ):
            raise ApiError(
                403,
                "FORBIDDEN_CONVERSATION",
                "You do not have permission to access this conversation.",
                "Start a new conversation or log in with the account that created it.",
            )
    else:
        conversation = create_conversation(
            db,
            user_id=user_id,
            guest_session_id=guest_session_id,
            title=payload.message[:60].strip(),
            language=payload.languageHint or "ar",
        )
        is_new_conversation = True

    prior_records = get_conversation_messages(
        db,
        conversation.conversationId,
        limit=settings.CHAT_HISTORY_LIMIT,
    )
    history = [
        ChatTurn(
            role="assistant" if r.role == "assistant" else "user",
            content=r.content,
        )
        for r in prior_records
    ]

    try:
        rag_result = await pipeline.answer_question(
            payload.message,
            history=history,
            language_hint=payload.languageHint,
        )
    except Exception:
        # Don't leave an empty conversation behind when the AI call fails
        # (e.g. 503 AI_SERVICE_UNAVAILABLE / EMBEDDING_UNAVAILABLE).
        if is_new_conversation:
            delete_conversation(db, conversation)
        raise

    add_message(
        db,
        conversation=conversation,
        role="user",
        content=payload.message,
        language=rag_result.language,
        urgency_level=rag_result.urgency_level,
    )

    citation_dicts = [asdict(c) for c in rag_result.citations]
    assistant_record = add_message(
        db,
        conversation=conversation,
        role="assistant",
        content=rag_result.answer,
        language=rag_result.language,
        urgency_level=rag_result.urgency_level,
        insufficient_evidence=rag_result.insufficient_evidence,
        citations=citation_dicts,
        model_used=rag_result.model_used,
        latency_ms=rag_result.latency_ms,
    )

    log_chat_event(
        request_id=str(uuid.uuid4())[:8],
        conversation_id=conversation.conversationId,
        actor_type="user" if user_id is not None else "guest",
        language=rag_result.language,
        urgency_level=rag_result.urgency_level,
        retrieved_count=len(rag_result.retrieved_chunks),
        insufficient_evidence=rag_result.insufficient_evidence,
        model_used=rag_result.model_used,
        latency_ms=rag_result.latency_ms,
    )

    return ChatMessageResponse(
        conversationId=conversation.conversationId,
        sessionId=None if user_id is not None else guest_session_id,
        messageId=assistant_record.messageId,
        answer=rag_result.answer,
        language="ar" if rag_result.language == "ar" else "en",
        isEgyptianDialect=rag_result.is_egyptian_dialect,
        urgencyLevel=rag_result.urgency_level,  # type: ignore[arg-type]
        insufficientEvidence=rag_result.insufficient_evidence,
        needsClarification=rag_result.needs_clarification,
        citations=_to_citation_schemas(citation_dicts),
        modelUsed=rag_result.model_used,
        providerUsed=rag_result.provider_used,
        latencyMs=rag_result.latency_ms,
        createdAt=assistant_record.createdAt,
    )


@router.get("/conversations", response_model=list[ConversationSummarySchema])
def list_conversations(
    request: Request,
    current_user: OptionalCurrentUser,
    db: SessionDep,
    x_chat_session_id: str | None = Header(default=None),
) -> list[ConversationSummarySchema]:
    user_id, guest_session_id, _ = _resolve_actor_keys(
        current_user, request, x_chat_session_id=x_chat_session_id
    )
    rows = list_conversations_for_actor(
        db, user_id=user_id, guest_session_id=guest_session_id
    )
    return [
        ConversationSummarySchema(
            conversationId=row.conversationId,
            title=row.title,
            language=row.language,
            createdAt=row.createdAt,
            updatedAt=row.updatedAt,
        )
        for row in rows
    ]


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailSchema)
def get_conversation_detail(
    conversation_id: str,
    request: Request,
    current_user: OptionalCurrentUser,
    db: SessionDep,
    x_chat_session_id: str | None = Header(default=None),
) -> ConversationDetailSchema:
    user_id, guest_session_id, _ = _resolve_actor_keys(
        current_user, request, x_chat_session_id=x_chat_session_id
    )
    conversation = find_conversation_by_id(db, conversation_id)
    if conversation is None:
        raise ApiError(
            404,
            "CONVERSATION_NOT_FOUND",
            "The requested conversation does not exist.",
            "Check the conversation ID or start a new chat.",
        )
    if not can_actor_access_conversation(
        conversation, user_id=user_id, guest_session_id=guest_session_id
    ):
        raise ApiError(
            403,
            "FORBIDDEN_CONVERSATION",
            "You do not have permission to view this conversation.",
            "Log in with the owning account or provide the matching session ID.",
        )

    messages = get_conversation_messages(db, conversation_id)
    return ConversationDetailSchema(
        conversationId=conversation.conversationId,
        title=conversation.title,
        language=conversation.language,
        createdAt=conversation.createdAt,
        updatedAt=conversation.updatedAt,
        messages=[
            ChatMessageItemSchema(
                messageId=m.messageId,
                role="assistant" if m.role == "assistant" else "user",
                content=m.content,
                language=m.language,
                urgencyLevel=m.urgencyLevel,
                insufficientEvidence=m.insufficientEvidence,
                citations=_to_citation_schemas(json.loads(m.citationsJson or "[]")),
                modelUsed=m.modelUsed,
                latencyMs=m.latencyMs,
                createdAt=m.createdAt,
            )
            for m in messages
        ],
    )


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_conversation(
    conversation_id: str,
    request: Request,
    current_user: OptionalCurrentUser,
    db: SessionDep,
    x_chat_session_id: str | None = Header(default=None),
) -> Response:
    user_id, guest_session_id, _ = _resolve_actor_keys(
        current_user, request, x_chat_session_id=x_chat_session_id
    )
    conversation = find_conversation_by_id(db, conversation_id)
    if conversation is None:
        raise ApiError(
            404,
            "CONVERSATION_NOT_FOUND",
            "The requested conversation does not exist.",
            "Refresh your conversation list.",
        )
    if not can_actor_access_conversation(
        conversation, user_id=user_id, guest_session_id=guest_session_id
    ):
        raise ApiError(
            403,
            "FORBIDDEN_CONVERSATION",
            "You do not have permission to delete this conversation.",
            "Log in with the owning account or provide the matching session ID.",
        )

    delete_conversation(db, conversation)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
