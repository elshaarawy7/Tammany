from dataclasses import dataclass
import re
import time

from app.core.config import Settings, settings
from app.rag.arabic_nlp import (
    detect_language,
    expand_medical_query,
    is_egyptian_arabic,
    preprocess_query,
)
from app.rag.embeddings import EmbeddingProvider, create_embedding_provider
from app.rag.llm import ChatTurn, LLMProvider, create_llm_provider
from app.rag.prompts import (
    build_clarification_prompt_answer,
    build_insufficient_evidence_answer,
    build_system_prompt,
    format_retrieved_context,
)
from app.rag.safety import (
    EDUCATIONAL_DISCLAIMER_AR,
    EDUCATIONAL_DISCLAIMER_EN,
    SafetyAssessment,
    assess_safety,
)
from app.rag.vector_store import QdrantMedicalVectorStore, RetrievedChunk, create_vector_store

_CITATION_TAG_RE = re.compile(r"\[(\d+)\]")
_URL_RE = re.compile(r"https?://[^\s\)\]\>\"']+")


@dataclass(frozen=True)
class VerifiedCitation:
    index: int
    doc_id: str
    title: str
    section: str
    source_org: str
    url: str
    language: str
    snippet: str
    score: float


@dataclass(frozen=True)
class RagResponse:
    answer: str
    language: str
    is_egyptian_dialect: bool
    urgency_level: str
    insufficient_evidence: bool
    needs_clarification: bool
    citations: list[VerifiedCitation]
    retrieved_chunks: list[RetrievedChunk]
    model_used: str
    provider_used: str
    latency_ms: int
    hallucinated_citations_stripped: int


def _contextualize_retrieval_query(
    current_query: str,
    history: list[ChatTurn],
) -> str:
    """Include previous user context for short follow-up questions like 'What about children?'."""
    word_count = len(current_query.split())
    if word_count > 10 or not history:
        return current_query
    previous_users = [turn.content for turn in history if turn.role == "user"]
    if not previous_users:
        return current_query
    last_topic = previous_users[-1][:240]
    return f"{last_topic} | {current_query}"


def _filter_relevant_chunks(
    candidates: list[RetrievedChunk],
    *,
    similarity_threshold: float,
) -> list[RetrievedChunk]:
    """Retain chunks meeting semantic cosine similarity threshold."""
    return [chunk for chunk in candidates if chunk.dense_score >= similarity_threshold]


def _validate_and_ground_answer(
    raw_answer: str,
    *,
    language: str,
    safety: SafetyAssessment,
    context_chunks: list[RetrievedChunk],
) -> tuple[str, list[VerifiedCitation], int]:
    """Verify inline citation indices, strip ungrounded URLs, and enforce safety notices."""
    max_idx = len(context_chunks)
    stripped_count = 0
    valid_indices_in_order: list[int] = []
    allowed_urls = {chunk.url for chunk in context_chunks}

    def _check_citation(match: re.Match[str]) -> str:
        nonlocal stripped_count
        idx = int(match.group(1))
        if 1 <= idx <= max_idx:
            if idx not in valid_indices_in_order:
                valid_indices_in_order.append(idx)
            return match.group(0)
        stripped_count += 1
        return ""

    cleaned = _CITATION_TAG_RE.sub(_check_citation, raw_answer).strip()

    # Remove any unverified URLs hallucinated by the model.
    def _check_url(match: re.Match[str]) -> str:
        nonlocal stripped_count
        url = match.group(0).rstrip(".,;:")
        if url in allowed_urls:
            return match.group(0)
        stripped_count += 1
        return ""

    cleaned = _URL_RE.sub(_check_url, cleaned)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    # Ensure urgent emergency directive appears prominently at the very top of emergency responses.
    if safety.urgency_level == "emergency":
        head = cleaned[:220]
        if language == "ar":
            if "123" not in head and "طوارئ" not in head and "إسعاف" not in head:
                cleaned = f"{safety.emergency_notice_ar}\n\n{cleaned}"
        else:
            if "emergency" not in head.lower() and "123" not in head:
                cleaned = f"{safety.emergency_notice_en}\n\n{cleaned}"

    # Append educational disclaimer if not already communicated.
    if language == "ar":
        if "توعية" not in cleaned and "استشارة الطبيب" not in cleaned and "لا تغني" not in cleaned and "لا تُغني" not in cleaned:
            cleaned = f"{cleaned}\n\n{EDUCATIONAL_DISCLAIMER_AR}"
    else:
        if "not a substitute" not in cleaned.lower() and "educational" not in cleaned.lower():
            cleaned = f"{cleaned}\n\n{EDUCATIONAL_DISCLAIMER_EN}"

    # Build verified citations ordered by appearance (or top retrieved if model omitted [n]).
    selected_indices = valid_indices_in_order if valid_indices_in_order else list(range(1, min(3, max_idx) + 1))
    citations: list[VerifiedCitation] = []
    seen_urls: set[str] = set()
    for idx in selected_indices:
        chunk = context_chunks[idx - 1]
        if chunk.url in seen_urls:
            continue
        seen_urls.add(chunk.url)
        snippet = chunk.text[:220].strip() + ("..." if len(chunk.text) > 220 else "")
        citations.append(
            VerifiedCitation(
                index=idx,
                doc_id=chunk.doc_id,
                title=chunk.title,
                section=chunk.section,
                source_org=chunk.source_org,
                url=chunk.url,
                language=chunk.language,
                snippet=snippet,
                score=chunk.dense_score,
            )
        )

    return cleaned, citations, stripped_count


class MedicalRagPipeline:
    """Complete Retrieval-Augmented Generation pipeline for Tammany."""

    def __init__(
        self,
        *,
        vector_store: QdrantMedicalVectorStore | None = None,
        embedder: EmbeddingProvider | None = None,
        llm: LLMProvider | None = None,
        cfg: Settings = settings,
    ) -> None:
        self.cfg = cfg
        self.vector_store = vector_store or create_vector_store(cfg)
        self.embedder = embedder or create_embedding_provider(cfg)
        self.llm = llm or create_llm_provider(cfg)

    async def answer_question(
        self,
        user_message: str,
        *,
        history: list[ChatTurn] | None = None,
        language_hint: str | None = None,
        similarity_threshold: float | None = None,
        top_k: int | None = None,
    ) -> RagResponse:
        started = time.perf_counter()
        history = history or []
        threshold = similarity_threshold if similarity_threshold is not None else self.cfg.RAG_SIMILARITY_THRESHOLD
        k = top_k if top_k is not None else self.cfg.RAG_TOP_K

        cleaned_query = preprocess_query(user_message)
        language = detect_language(cleaned_query, language_hint=language_hint)
        egyptian = language == "ar" and is_egyptian_arabic(cleaned_query)
        safety = assess_safety(cleaned_query, has_history=len(history) > 0)

        if safety.is_prescription_or_stop_request and safety.urgency_level != "emergency":
            refusal = (
                "لا يمكنني وصف أدوية أو تحديد جرعات دوائية مخصصة أو التوصية بتعديل أو إيقاف علاج موصوف من الطبيب. "
                "يرجى مراجعة الطبيب المعالج أو الصيدلي لتقييم حالتك وتحديد الخطة العلاجية والجرعة المناسبة بأمان.\n\n"
                f"{EDUCATIONAL_DISCLAIMER_AR}"
                if language == "ar"
                else "I cannot prescribe medications, determine personal dosages, or advise changing or stopping a prescribed treatment. "
                "Please consult a licensed doctor or pharmacist to safely evaluate your condition and determine the appropriate medication plan.\n\n"
                f"{EDUCATIONAL_DISCLAIMER_EN}"
            )
            return RagResponse(
                answer=refusal,
                language=language,
                is_egyptian_dialect=egyptian,
                urgency_level=safety.urgency_level,
                insufficient_evidence=True,
                needs_clarification=False,
                citations=[],
                retrieved_chunks=[],
                model_used=self.llm.model_name,
                provider_used=self.llm.provider_name,
                latency_ms=int((time.perf_counter() - started) * 1000),
                hallucinated_citations_stripped=0,
            )

        # Build contextualized + bilingual expanded query for retrieval.
        contextual_query = _contextualize_retrieval_query(cleaned_query, history)
        expanded_query = expand_medical_query(contextual_query)

        query_vector = await self.embedder.embed_query(expanded_query)
        candidates = self.vector_store.search(
            query_vector=query_vector,
            query_text_for_bm25=expanded_query,
            top_k=self.cfg.RAG_FETCH_K,
            fetch_k=self.cfg.RAG_FETCH_K,
            hybrid_alpha=self.cfg.RAG_HYBRID_ALPHA,
        )
        relevant = _filter_relevant_chunks(candidates, similarity_threshold=threshold)[:k]

        if not relevant:
            if safety.needs_clarification:
                fallback = build_clarification_prompt_answer(language)
            else:
                fallback = build_insufficient_evidence_answer(language, safety)
            return RagResponse(
                answer=fallback,
                language=language,
                is_egyptian_dialect=egyptian,
                urgency_level=safety.urgency_level,
                insufficient_evidence=not safety.needs_clarification,
                needs_clarification=safety.needs_clarification,
                citations=[],
                retrieved_chunks=candidates[:k],
                model_used=self.llm.model_name,
                provider_used=self.llm.provider_name,
                latency_ms=int((time.perf_counter() - started) * 1000),
                hallucinated_citations_stripped=0,
            )

        context_block = format_retrieved_context(relevant, max_chars=self.cfg.RAG_MAX_CONTEXT_CHARS)
        system_prompt = build_system_prompt(language, safety)

        trimmed_history = history[-self.cfg.CHAT_HISTORY_LIMIT :] if self.cfg.CHAT_HISTORY_LIMIT > 0 else []
        turns: list[ChatTurn] = [ChatTurn(role="system", content=system_prompt)]
        turns.extend(trimmed_history)
        turns.append(
            ChatTurn(
                role="user",
                content=(
                    f"RETRIEVED MEDICAL SOURCES:\n{context_block}\n\n"
                    f"USER QUESTION:\n{cleaned_query}\n\n"
                    "Answer strictly from the retrieved sources above and include inline citations like [1]."
                ),
            )
        )

        llm_result = await self.llm.generate(turns, temperature=0.15, max_tokens=650)
        validated_answer, citations, stripped_count = _validate_and_ground_answer(
            llm_result.text,
            language=language,
            safety=safety,
            context_chunks=relevant,
        )

        return RagResponse(
            answer=validated_answer,
            language=language,
            is_egyptian_dialect=egyptian,
            urgency_level=safety.urgency_level,
            insufficient_evidence=False,
            needs_clarification=safety.needs_clarification,
            citations=citations,
            retrieved_chunks=relevant,
            model_used=llm_result.model,
            provider_used=llm_result.provider,
            latency_ms=int((time.perf_counter() - started) * 1000),
            hallucinated_citations_stripped=stripped_count,
        )
