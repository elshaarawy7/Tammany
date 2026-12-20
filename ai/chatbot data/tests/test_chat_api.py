import asyncio
import json
import logging
import os
import shutil
import tempfile
import time
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

TEST_DIR = tempfile.mkdtemp(prefix="medical_chat_test_")
TEST_SECRET = "0123456789abcdef" * 4
os.environ["DATABASE_URL"] = f"sqlite:///{Path(TEST_DIR, 'test_chat.db').as_posix()}"
os.environ["JWT_SECRET_KEY"] = TEST_SECRET

from app.core.config import settings  # noqa: E402
from app.core.error_handler import ApiError  # noqa: E402
from app.core.rate_limit import chat_rate_limiter  # noqa: E402
from app.db.database import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.rag.chunker import MedicalDocument, chunk_medical_document, compute_sha256  # noqa: E402
from app.rag.embeddings import EmbeddingProvider, GeminiEmbeddingProvider  # noqa: E402
from app.rag.ingest import ensure_corpus_indexed, save_documents_jsonl  # noqa: E402
from app.rag.llm import ChatTurn, GeminiLLMProvider, LLMProvider, LLMResult  # noqa: E402
from app.rag.pipeline import MedicalRagPipeline  # noqa: E402
from app.rag.vector_store import QdrantMedicalVectorStore  # noqa: E402
from app.routers.chat import get_rag_pipeline  # noqa: E402


class MockEmbedder(EmbeddingProvider):
    model_name = "mock-bge-m3"

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            low = t.lower()
            vec = [
                1.0 if ("burn" in low or "حرق" in low or "حروق" in low) else 0.0,
                1.0 if ("chest" in low or "heart" in low or "صدر" in low or "قلب" in low) else 0.0,
                1.0 if ("fever" in low or "حرار" in low or "سخوني" in low or "حمى" in low or "child" in low or "طفل" in low) else 0.0,
                0.05,
            ]
            norm = sum(x * x for x in vec) ** 0.5
            out.append([x / norm for x in vec])
        return out


class MockMedicalLLM(LLMProvider):
    provider_name = "mock"
    model_name = "mock-medical-llm"

    def __init__(self) -> None:
        self.received_histories: list[list[ChatTurn]] = []

    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 850,
    ) -> LLMResult:
        self.received_histories.append(messages)
        user_prompt = messages[-1].content
        if "العربية" in messages[0].content or any("\u0600" <= ch <= "\u06ff" for ch in user_prompt.split("USER QUESTION:")[-1]):
            reply = "وفقاً للمصادر الطبية المعتمدة، يُنصح بتبريد الحرق بماء جارٍ فاتر لمدة 20 دقيقة [1]."
        else:
            reply = "According to the retrieved medical sources, cool minor burns under cool running water for 20 minutes [1]."
        return LLMResult(
            text=reply,
            model=self.model_name,
            provider=self.provider_name,
            latency_ms=15,
        )


def _build_test_pipeline() -> tuple[MedicalRagPipeline, MockMedicalLLM]:
    store = QdrantMedicalVectorStore(collection_name="chat_api_test", in_memory=True)
    embedder = MockEmbedder()
    docs = [
        MedicalDocument(
            doc_id="who_ar_burns",
            title="الحروق - منظمة الصحة العالمية",
            url="https://www.who.int/ar/news-room/fact-sheets/detail/burns",
            source_org="WHO",
            language="ar",
            category="first_aid",
            text="## الإسعافات الأولية للحروق\nبرد الحرق بماء جارٍ لمدة 20 دقيقة وتجنب وضع الثلج أو معجون الأسنان.",
            fetched_at="2026-12-17T00:00:00Z",
            content_sha256=compute_sha256("ar_burns"),
        ),
        MedicalDocument(
            doc_id="nhs_chest_pain",
            title="Chest pain - NHS",
            url="https://www.nhs.uk/conditions/chest-pain/",
            source_org="NHS",
            language="en",
            category="emergency",
            text="## Chest pain emergency\nCall emergency services immediately if chest pain feels heavy, tight, or spreads to your arm or jaw.",
            fetched_at="2026-12-17T00:00:00Z",
            content_sha256=compute_sha256("en_chest"),
        ),
        MedicalDocument(
            doc_id="nhs_fever_children",
            title="Fever in children - NHS",
            url="https://www.nhs.uk/conditions/fever-in-children/",
            source_org="NHS",
            language="en",
            category="symptoms",
            text="## Fever in children\nA high temperature is common in children. Keep the child hydrated and seek urgent advice for infants under 3 months.",
            fetched_at="2026-12-17T00:00:00Z",
            content_sha256=compute_sha256("en_fever_child"),
        ),
    ]
    import asyncio
    all_chunks = [c for d in docs for c in chunk_medical_document(d)]
    vecs = asyncio.run(embedder.embed_texts([c.embed_text for c in all_chunks]))
    store.upsert_chunks(all_chunks, vecs)

    llm = MockMedicalLLM()
    pipeline = MedicalRagPipeline(vector_store=store, embedder=embedder, llm=llm, cfg=settings)
    return pipeline, llm


@pytest.fixture(scope="session", autouse=True)
def cleanup_temp_dir():
    yield
    engine.dispose()
    shutil.rmtree(TEST_DIR, ignore_errors=True)


@pytest.fixture()
def api_client():
    pipeline, mock_llm = _build_test_pipeline()
    app.dependency_overrides[get_rag_pipeline] = lambda: pipeline
    chat_rate_limiter.reset()
    with TestClient(app) as client:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM chat_messages"))
            conn.execute(text("DELETE FROM chat_conversations"))
        yield client, pipeline, mock_llm
    app.dependency_overrides.clear()
    pipeline.vector_store.close()


def _make_user_token(user_id: int, email: str) -> str:
    now = int(time.time())
    return jwt.encode(
        {"sub": str(user_id), "email": email, "iat": now, "exp": now + 3600},
        TEST_SECRET,
        algorithm="HS256",
    )


def test_chat_status_reports_indexed_chunks(api_client):
    client, _, _ = api_client
    resp = client.get("/api/v1/chat/status")
    assert resp.status_code == 200
    body = resp.json()
    assert body["ragReady"] is True
    assert body["indexedChunks"] == 3
    assert body["chatModel"] == "mock-medical-llm"


def test_arabic_and_followup_conversation_context(api_client):
    client, _, mock_llm = api_client
    session_id = "guest-session-123456"

    first = client.post(
        "/api/v1/chat/message",
        json={"message": "ايدي اتحرقت بمية سخنة اعمل ايه؟", "sessionId": session_id},
    )
    assert first.status_code == 200
    data1 = first.json()
    assert data1["language"] == "ar"
    assert data1["isEgyptianDialect"] is True
    assert data1["insufficientEvidence"] is False
    assert len(data1["citations"]) >= 1
    assert data1["citations"][0]["url"] == "https://www.who.int/ar/news-room/fact-sheets/detail/burns"

    convo_id = data1["conversationId"]
    second = client.post(
        "/api/v1/chat/message",
        json={
            "message": "And what if a child has fever?",
            "conversationId": convo_id,
            "sessionId": session_id,
        },
    )
    assert second.status_code == 200
    data2 = second.json()
    assert data2["language"] == "en"
    # Verify prior history turns were passed into the LLM.
    last_turns = mock_llm.received_histories[-1]
    assert any("اتحرقت" in t.content for t in last_turns if t.role == "user")


def test_emergency_detection_and_out_of_kb_refusal(api_client):
    client, _, _ = api_client
    emerg = client.post(
        "/api/v1/chat/message",
        json={"message": "I have crushing chest pain spreading to my arm", "sessionId": "guest-emerg-1234"},
    )
    assert emerg.status_code == 200
    assert emerg.json()["urgencyLevel"] == "emergency"
    assert "emergency" in emerg.json()["answer"].lower() or "123" in emerg.json()["answer"]

    out_of_kb = client.post(
        "/api/v1/chat/message",
        json={"message": "Who won the football match yesterday?", "sessionId": "guest-ooc-123456"},
    )
    assert out_of_kb.status_code == 200
    assert out_of_kb.json()["insufficientEvidence"] is True
    assert out_of_kb.json()["citations"] == []


def test_auth_isolation_and_privacy_safe_logging(api_client, caplog):
    client, _, _ = api_client
    token_a = _make_user_token(101, "usera@example.com")
    token_b = _make_user_token(102, "userb@example.com")

    sensitive_text = "My chest pain hurts badly and my private secret symptom XYZ999"
    with caplog.at_level(logging.INFO, logger="tammany.chat"):
        create_resp = client.post(
            "/api/v1/chat/message",
            headers={"Authorization": f"Bearer {token_a}"},
            json={"message": sensitive_text},
        )
    assert create_resp.status_code == 200
    convo_id = create_resp.json()["conversationId"]

    # Ensure raw medical text was never logged.
    assert "XYZ999" not in caplog.text
    assert "chest pain hurts" not in caplog.text

    # User B cannot access or delete User A's conversation.
    assert client.get(
        f"/api/v1/chat/conversations/{convo_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    ).status_code == 403
    assert client.delete(
        f"/api/v1/chat/conversations/{convo_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    ).status_code == 403

    # Malformed token rejected with 401 SESSION_EXPIRED.
    bad_auth = client.get(
        "/api/v1/chat/conversations",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert bad_auth.status_code == 401
    assert bad_auth.json()["errorType"] == "SESSION_EXPIRED"

    # Owner can list, view, and delete.
    assert len(client.get("/api/v1/chat/conversations", headers={"Authorization": f"Bearer {token_a}"}).json()) == 1
    assert client.delete(
        f"/api/v1/chat/conversations/{convo_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    ).status_code == 204
    assert client.get(
        f"/api/v1/chat/conversations/{convo_id}",
        headers={"Authorization": f"Bearer {token_a}"},
    ).status_code == 404


def test_ai_failure_does_not_leave_empty_conversation(api_client, monkeypatch):
    client, pipeline, _ = api_client
    session_id = "ai-fail-session-1234"

    async def _boom(*args, **kwargs):
        raise ApiError(
            503,
            "AI_SERVICE_UNAVAILABLE",
            "Could not connect to the AI service.",
            "Try again shortly.",
        )

    monkeypatch.setattr(pipeline, "answer_question", _boom)
    resp = client.post(
        "/api/v1/chat/message",
        json={"message": "burn first aid", "sessionId": session_id},
    )
    assert resp.status_code == 503
    assert resp.json()["errorType"] == "AI_SERVICE_UNAVAILABLE"

    listed = client.get(
        "/api/v1/chat/conversations", headers={"X-Chat-Session-Id": session_id}
    )
    assert listed.status_code == 200
    assert listed.json() == []


def test_validation_and_rate_limiting(api_client, monkeypatch):
    client, _, _ = api_client
    bad_resp = client.post("/api/v1/chat/message", json={"message": "   "})
    assert bad_resp.status_code == 422
    assert bad_resp.json()["errorType"] == "VALIDATION_ERROR"

    monkeypatch.setattr(chat_rate_limiter, "max_requests", 2)
    assert client.post("/api/v1/chat/message", json={"message": "burn first aid", "sessionId": "rate-test-1234"}).status_code == 200
    assert client.post("/api/v1/chat/message", json={"message": "burn first aid", "sessionId": "rate-test-1234"}).status_code == 200
    limited = client.post("/api/v1/chat/message", json={"message": "burn first aid", "sessionId": "rate-test-1234"})
    assert limited.status_code == 429
    assert limited.json()["errorType"] == "RATE_LIMIT_EXCEEDED"


def _tiny_corpus(path: Path) -> None:
    docs = [
        MedicalDocument(
            doc_id="who_ar_burns",
            title="الحروق - منظمة الصحة العالمية",
            url="https://www.who.int/ar/news-room/fact-sheets/detail/burns",
            source_org="WHO",
            language="ar",
            category="first_aid",
            text="## الإسعافات الأولية للحروق\nبرد الحرق بماء جارٍ لمدة 20 دقيقة.",
            fetched_at="2026-12-17T00:00:00Z",
            content_sha256=compute_sha256("auto_ar_burns"),
        ),
        MedicalDocument(
            doc_id="nhs_chest_pain",
            title="Chest pain - NHS",
            url="https://www.nhs.uk/conditions/chest-pain/",
            source_org="NHS",
            language="en",
            category="emergency",
            text="## Chest pain emergency\nCall emergency services if chest pain spreads to your arm.",
            fetched_at="2026-12-17T00:00:00Z",
            content_sha256=compute_sha256("auto_en_chest"),
        ),
    ]
    save_documents_jsonl(docs, path)


def test_ensure_corpus_indexed_is_idempotent(tmp_path):
    corpus = tmp_path / "docs.jsonl"
    _tiny_corpus(corpus)
    store = QdrantMedicalVectorStore(collection_name="auto_ingest_test", in_memory=True)
    try:
        first = asyncio.run(
            ensure_corpus_indexed(embedder=MockEmbedder(), vector_store=store, corpus_path=corpus)
        )
        assert first is not None and first.indexed_docs == 2
        chunks_after_first = store.count_chunks()
        assert chunks_after_first > 0

        second = asyncio.run(
            ensure_corpus_indexed(embedder=MockEmbedder(), vector_store=store, corpus_path=corpus)
        )
        assert second is not None
        assert second.indexed_docs == 0 and second.skipped_unchanged_docs == 2
        assert store.count_chunks() == chunks_after_first
    finally:
        store.close()


def test_ensure_corpus_indexed_never_raises(tmp_path):
    store = QdrantMedicalVectorStore(collection_name="auto_ingest_missing", in_memory=True)
    try:
        missing = tmp_path / "nope.jsonl"
        assert asyncio.run(
            ensure_corpus_indexed(embedder=MockEmbedder(), vector_store=store, corpus_path=missing)
        ) is None

        class BrokenEmbedder(EmbeddingProvider):
            model_name = "broken"

            async def embed_texts(self, texts):
                raise RuntimeError("embedding service down")

        corpus = tmp_path / "docs.jsonl"
        _tiny_corpus(corpus)
        assert asyncio.run(
            ensure_corpus_indexed(
                embedder=BrokenEmbedder(),
                vector_store=store,
                corpus_path=corpus,
                max_rounds=2,
                retry_delay_seconds=0,
            )
        ) is None
    finally:
        store.close()


def test_startup_auto_ingest_populates_empty_store(monkeypatch, tmp_path):
    import app.main as main_module

    corpus = tmp_path / "docs.jsonl"
    _tiny_corpus(corpus)
    store = QdrantMedicalVectorStore(collection_name="startup_auto_ingest", in_memory=True)
    pipeline = MedicalRagPipeline(
        vector_store=store, embedder=MockEmbedder(), llm=MockMedicalLLM(), cfg=settings
    )

    async def _ingest_tiny(**kwargs):
        return await ensure_corpus_indexed(corpus_path=corpus, **kwargs)

    monkeypatch.setattr(settings, "AUTO_INGEST_ON_STARTUP", True)
    monkeypatch.setattr(main_module, "MedicalRagPipeline", lambda cfg: pipeline)
    monkeypatch.setattr(main_module, "ensure_corpus_indexed", _ingest_tiny)
    app.state.rag_pipeline = None
    chat_rate_limiter.reset()

    with TestClient(app) as client:
        indexed = 0
        for _ in range(50):
            indexed = client.get("/api/v1/chat/status").json()["indexedChunks"]
            if indexed > 0:
                break
            time.sleep(0.1)
        assert indexed > 0
        assert client.get("/api/v1/chat/status").json()["ragReady"] is True
    app.state.rag_pipeline = None


def _patch_gemini_http(monkeypatch, responses):
    """Make GeminiEmbeddingProvider talk to a scripted in-process transport."""
    import httpx

    import app.rag.embeddings as emb_module

    calls = {"n": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        item = responses[min(calls["n"], len(responses) - 1)]
        calls["n"] += 1
        return item

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        emb_module.httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )

    async def _no_sleep(_seconds):
        return None

    monkeypatch.setattr(emb_module.asyncio, "sleep", _no_sleep)
    return calls


def test_gemini_embeddings_retry_on_rate_limit_and_accept_both_shapes(monkeypatch):
    import httpx

    calls = _patch_gemini_http(
        monkeypatch,
        [
            httpx.Response(429, json={"error": "rate limited"}),
            httpx.Response(200, json={"embeddings": [{"values": [3.0, 4.0]}]}),
            httpx.Response(200, json={"embedding": {"values": [0.0, 2.0]}}),
        ],
    )
    provider = GeminiEmbeddingProvider(api_key="test-key", model="gemini-embedding-2")
    vectors = asyncio.run(provider.embed_texts(["a", "b"]))
    assert calls["n"] == 3  # one retry after the 429
    assert vectors[0] == pytest.approx([0.6, 0.8])
    assert vectors[1] == pytest.approx([0.0, 1.0])


def test_gemini_embeddings_give_up_after_repeated_rate_limits(monkeypatch):
    import httpx

    _patch_gemini_http(monkeypatch, [httpx.Response(429, json={})])
    provider = GeminiEmbeddingProvider(api_key="test-key", model="gemini-embedding-2")
    with pytest.raises(ApiError) as exc:
        asyncio.run(provider.embed_texts(["a"]))
    assert exc.value.error_type == "EMBEDDING_ERROR"


def _patch_gemini_chat_http(monkeypatch, response):
    import httpx

    import app.rag.llm as llm_module

    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return response

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        llm_module.httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    return requests


def test_gemini_chat_uses_v1beta_generate_content_endpoint(monkeypatch):
    import httpx

    requests = _patch_gemini_chat_http(
        monkeypatch,
        httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Hello"}]}}]},
        ),
    )
    provider = GeminiLLMProvider(api_key="test-key", model="gemini-2.5-flash")

    result = asyncio.run(provider.generate([ChatTurn(role="user", content="Hi")]))

    assert result.text == "Hello"
    assert requests[0].url.path == (
        "/v1beta/models/gemini-2.5-flash:generateContent"
    )
    assert str(requests[0].url.params) == "key=test-key"


def test_gemini_chat_discovers_caches_and_retries_with_available_flash_model(
    monkeypatch, api_client
):
    import httpx

    import app.rag.llm as llm_module

    requests = []
    responses = [
        httpx.Response(404, json={"error": {"message": "model not found"}}),
        httpx.Response(
            200,
            json={
                "models": [
                    {
                        "name": "models/gemini-3.0-flash-preview",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-2.0-flash",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-2.5-flash",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-2.5-flash-image",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-2.5-flash-embedding",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                    {
                        "name": "models/gemini-3.0-flash",
                        "supportedGenerationMethods": ["embedContent"],
                    },
                ]
            },
        ),
        httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Recovered"}]}}]},
        ),
        httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "Cached"}]}}]},
        ),
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return responses[len(requests) - 1]

    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        llm_module.httpx,
        "AsyncClient",
        lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw),
    )
    provider = GeminiLLMProvider(api_key="test-key", model="gemini-2.5-flash-old")

    first = asyncio.run(provider.generate([ChatTurn(role="user", content="Hi")]))
    second = asyncio.run(provider.generate([ChatTurn(role="user", content="Again")]))

    assert first.text == "Recovered"
    assert second.text == "Cached"
    assert provider.model_name == "gemini-2.5-flash"
    assert requests[0].url.path.endswith("/gemini-2.5-flash-old:generateContent")
    assert requests[1].url.path == "/v1beta/models"
    assert str(requests[1].url.params) == "key=test-key"
    assert requests[2].url.path.endswith("/gemini-2.5-flash:generateContent")
    assert requests[3].url.path.endswith("/gemini-2.5-flash:generateContent")

    client, pipeline, _ = api_client
    pipeline.llm = provider
    assert client.get("/api/v1/chat/status").json()["chatModel"] == "gemini-2.5-flash"


def test_gemini_chat_surfaces_google_error_without_api_key(monkeypatch, caplog):
    import httpx

    requests = _patch_gemini_chat_http(
        monkeypatch,
        httpx.Response(
            404,
            json={
                "error": {
                    "message": "models/gemini-2.5-flash was not found; key=test-key",
                    "status": "NOT_FOUND",
                }
            },
        ),
    )
    provider = GeminiLLMProvider(api_key="test-key", model="gemini-2.5-flash")

    with pytest.raises(ApiError) as exc:
        asyncio.run(provider.generate([ChatTurn(role="user", content="Hi")]))

    assert requests[0].url.path.endswith(":generateContent")
    assert "models/gemini-2.5-flash was not found" in exc.value.message
    assert "test-key" not in exc.value.message
    assert "test-key" not in caplog.text
    assert "models/gemini-2.5-flash was not found" in caplog.text


def test_ensure_corpus_indexed_retries_until_embedding_recovers(tmp_path):
    corpus = tmp_path / "docs.jsonl"
    _tiny_corpus(corpus)
    store = QdrantMedicalVectorStore(collection_name="auto_ingest_retry", in_memory=True)
    try:
        class FlakyEmbedder(MockEmbedder):
            calls = 0

            async def embed_texts(self, texts):
                FlakyEmbedder.calls += 1
                if FlakyEmbedder.calls <= 2:
                    raise RuntimeError("429 rate limited")
                return await super().embed_texts(texts)

        summary = asyncio.run(
            ensure_corpus_indexed(
                embedder=FlakyEmbedder(),
                vector_store=store,
                corpus_path=corpus,
                max_rounds=5,
                retry_delay_seconds=0,
            )
        )
        assert summary is not None
        assert store.count_chunks() > 0
        assert FlakyEmbedder.calls >= 3
    finally:
        store.close()


def test_priority_sources_are_indexed_first():
    from app.rag.ingest import prioritise_documents

    def doc(doc_id, org):
        return MedicalDocument(
            doc_id=doc_id, title=doc_id, url="https://x", source_org=org, language="en",
            category="c", text="t", fetched_at="2026-01-01T00:00:00Z",
            content_sha256=compute_sha256(doc_id),
        )

    ordered = prioritise_documents([doc("a", "NINDS"), doc("b", "NHS"), doc("c", "WHO"), doc("d", "CDC")])
    assert [d.source_org for d in ordered] == ["WHO", "NHS", "CDC", "NINDS"]
