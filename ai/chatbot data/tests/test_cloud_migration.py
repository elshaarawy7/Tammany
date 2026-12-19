import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace

from google.genai import errors as genai_errors, types as genai_types
import pytest
from qdrant_client.http import models as qmodels

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import BASE_DIR, Settings, normalize_database_url
from app.core.error_handler import ApiError
from app.rag.chunker import MedicalDocument, chunk_medical_document, compute_sha256
from app.rag.embeddings import (
    BgeM3OnnxEmbeddingProvider,
    GeminiEmbeddingProvider,
    HuggingFaceEmbeddingProvider,
    create_embedding_provider,
)
from app.rag.llm import ChatTurn, GeminiLLMProvider, LLMProvider, LLMResult, create_llm_provider
from app.rag.migrate import migrate_qdrant_store
from app.rag.pipeline import MedicalRagPipeline
from app.rag.vector_store import QdrantMedicalVectorStore


def _has_local_qdrant_and_cached_onnx() -> bool:
    qdrant_dir = BASE_DIR / "data" / "qdrant_db"
    if not qdrant_dir.exists():
        return False
    try:
        from huggingface_hub import hf_hub_download

        hf_hub_download("Xenova/bge-m3", "tokenizer.json", local_files_only=True)
        hf_hub_download("Xenova/bge-m3", "onnx/model_int8.onnx", local_files_only=True)
        return True
    except Exception:  # noqa: BLE001
        return False


class _StubGeminiAsyncModels:
    def __init__(self, *, text: str = "Cool burns under cool running water [1].", error: Exception | None = None):
        self.text = text
        self.error = error
        self.last_generate_kwargs: dict | None = None
        self.embed_calls: list[dict] = []

    async def generate_content(self, **kwargs):
        self.last_generate_kwargs = kwargs
        if self.error is not None:
            raise self.error
        return SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(parts=[SimpleNamespace(text=self.text)]),
                )
            ],
            text=self.text,
            usage_metadata=SimpleNamespace(prompt_token_count=42, candidates_token_count=18),
        )

    async def embed_content(self, **kwargs):
        self.embed_calls.append(kwargs)
        contents = kwargs["contents"]
        dim = getattr(kwargs.get("config"), "output_dimensionality", None) or 4
        return SimpleNamespace(
            embeddings=[SimpleNamespace(values=[1.0] * dim) for _ in contents]
        )


class _StubGeminiClient:
    def __init__(self, models_impl: _StubGeminiAsyncModels):
        self.aio = SimpleNamespace(models=models_impl)


class _DeterministicEchoLLM(LLMProvider):
    provider_name = "gemini"
    model_name = "gemini-2.5-flash"

    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 850,
    ) -> LLMResult:
        question = messages[-1].content.split("USER QUESTION:")[-1]
        is_ar = any("\u0600" <= ch <= "\u06ff" for ch in question)
        text = (
            "وفقاً للمصادر الطبية الموثوقة، يُنصح بالتوجه للطوارئ أو تبريد الحرق بماء جارٍ لمدة 20 دقيقة [1]."
            if is_ar
            else "Based on verified medical guidance, cool minor thermal burns under cool running water for 20 minutes [1]."
        )
        return LLMResult(text=text, model=self.model_name, provider=self.provider_name, latency_ms=10)


def test_gemini_sdk_llm_request_shape_and_errors():
    stub_models = _StubGeminiAsyncModels(
        text="يُنصح بتبريد الحرق بماء جارٍ فاتر لمدة 20 دقيقة [1]."
    )
    provider = GeminiLLMProvider(
        api_key="test-secret-do-not-leak",
        model="gemini-2.5-flash",
        thinking_budget=0,
        client=_StubGeminiClient(stub_models),
    )

    result = asyncio.run(
        provider.generate(
            [
                ChatTurn(role="system", content="You are Tammany medical assistant."),
                ChatTurn(role="user", content="مرحبا"),
                ChatTurn(role="assistant", content="أهلاً بك."),
                ChatTurn(role="user", content="ايدي اتحرقت بمية سخنة"),
            ],
            temperature=0.15,
            max_tokens=650,
        )
    )
    assert result.provider == "gemini"
    assert result.model == "gemini-2.5-flash"
    assert result.prompt_tokens == 42
    assert result.completion_tokens == 18
    assert stub_models.last_generate_kwargs is not None
    cfg = stub_models.last_generate_kwargs["config"]
    assert isinstance(cfg, genai_types.GenerateContentConfig)
    assert "Tammany" in (cfg.system_instruction or "")
    assert cfg.thinking_config is not None
    assert cfg.thinking_config.thinking_budget == 0
    contents = stub_models.last_generate_kwargs["contents"]
    assert [c.role for c in contents] == ["user", "model", "user"]

    # Default thinking_budget=None keeps generous max_output_tokens floor.
    default_provider = GeminiLLMProvider(
        api_key="key",
        model="gemini-2.5-flash",
        client=_StubGeminiClient(stub_models),
    )
    asyncio.run(default_provider.generate([ChatTurn(role="user", content="hi")], max_tokens=650))
    assert stub_models.last_generate_kwargs["config"].max_output_tokens >= 1500

    # Missing API key raises actionable 503 AI_CONFIG_ERROR without key exposure.
    unconfigured = GeminiLLMProvider(api_key="", model="gemini-2.5-flash")
    with pytest.raises(ApiError) as missing_exc:
        asyncio.run(unconfigured.generate([ChatTurn(role="user", content="hi")]))
    assert missing_exc.value.status_code == 503
    assert missing_exc.value.error_type == "AI_CONFIG_ERROR"

    # Official SDK APIError 429 maps cleanly to 429 AI_RATE_LIMITED.
    rate_models = _StubGeminiAsyncModels(
        error=genai_errors.APIError(429, {"error": {"message": "Quota exceeded"}})
    )
    rate_provider = GeminiLLMProvider(
        api_key="key",
        model="gemini-2.5-flash",
        client=_StubGeminiClient(rate_models),
    )
    with pytest.raises(ApiError) as rate_exc:
        asyncio.run(rate_provider.generate([ChatTurn(role="user", content="hi")]))
    assert rate_exc.value.status_code == 429
    assert rate_exc.value.error_type == "AI_RATE_LIMITED"

    # Empty response maps cleanly to 502 AI_EMPTY_RESPONSE.
    empty_models = _StubGeminiAsyncModels(text="   ")
    empty_provider = GeminiLLMProvider(
        api_key="key",
        model="gemini-2.5-flash",
        client=_StubGeminiClient(empty_models),
    )
    with pytest.raises(ApiError) as empty_exc:
        asyncio.run(empty_provider.generate([ChatTurn(role="user", content="hi")]))
    assert empty_exc.value.status_code == 502
    assert empty_exc.value.error_type == "AI_EMPTY_RESPONSE"


def test_gemini_sdk_embeddings_task_types_and_providers():
    stub_models = _StubGeminiAsyncModels()
    emb = GeminiEmbeddingProvider(
        api_key="test-key",
        model="gemini-embedding-001",
        output_dimensionality=1024,
        client=_StubGeminiClient(stub_models),
    )
    doc_vecs = asyncio.run(emb.embed_texts(["Burns first aid"]))
    query_vec = asyncio.run(emb.embed_query("How to treat burns?"))
    assert len(doc_vecs[0]) == 1024
    assert len(query_vec) == 1024
    assert abs(sum(x * x for x in query_vec) - 1.0) < 1e-4
    assert stub_models.embed_calls[0]["config"].task_type == "RETRIEVAL_DOCUMENT"
    assert stub_models.embed_calls[1]["config"].task_type == "RETRIEVAL_QUERY"

    cfg = Settings(_env_file=None)
    assert cfg.AI_PROVIDER == "gemini"
    assert cfg.EMBEDDING_PROVIDER == "bge_m3_onnx"
    assert create_llm_provider(cfg, provider_override="ollama").provider_name == "ollama"
    assert isinstance(create_embedding_provider(cfg), BgeM3OnnxEmbeddingProvider)
    assert isinstance(create_embedding_provider(cfg, provider_override="huggingface"), HuggingFaceEmbeddingProvider)


def test_qdrant_cloud_configuration_and_payload_indexes():
    # Qdrant Cloud URL without API key must fail explicitly with VECTOR_DB_CONFIG_ERROR.
    with pytest.raises(ApiError) as cfg_err:
        QdrantMedicalVectorStore(
            collection_name="tammany_medical_kb",
            qdrant_url="https://example-cluster.eu-central-1.aws.cloud.qdrant.io:6333",
            qdrant_api_key="",
        )
    assert cfg_err.value.error_type == "VECTOR_DB_CONFIG_ERROR"

    # Simulate remote Qdrant Cloud client calls using a recording proxy around an in-memory QdrantClient.
    inner = QdrantMedicalVectorStore(collection_name="cloud_sim", in_memory=True)
    created_indexes: list[str] = []
    orig_create_idx = inner.client.create_payload_index

    def _record_index(*args, **kwargs):
        created_indexes.append(kwargs.get("field_name") or args[1])
        return orig_create_idx(*args, **kwargs)

    inner.client.create_payload_index = _record_index  # type: ignore[method-assign]
    remote_store = QdrantMedicalVectorStore(
        collection_name="cloud_sim",
        qdrant_url="https://example-cluster.cloud.qdrant.io:6333",
        qdrant_api_key="cloud-secret",
        client=inner.client,
    )
    assert remote_store.is_remote is True
    assert remote_store.storage_mode == "qdrant_cloud"

    remote_store.ensure_collection(4)
    assert set(created_indexes) == {"doc_id", "language", "category", "source_org", "content_sha256"}
    remote_store.close()


def test_qdrant_migration_is_idempotent_and_preserves_vectors(tmp_path: Path):
    src_dir = tmp_path / "src_qdrant"
    dst_dir = tmp_path / "dst_qdrant"
    src_store = QdrantMedicalVectorStore(collection_name="kb_mig", qdrant_path=str(src_dir), qdrant_url=None)
    dst_store = QdrantMedicalVectorStore(collection_name="kb_mig", qdrant_path=str(dst_dir), qdrant_url=None)

    try:
        doc1_text = "## Burns\nCool burns with cool running water for 20 minutes.\n\n## Severe Burns\nSeek urgent care for deep burns or facial burns covering large areas."
        doc2_text = "## Fever\nDrink plenty of fluids and rest. Consult a healthcare professional if fever persists."
        doc1 = MedicalDocument(
            doc_id="who_burns",
            title="Burns",
            url="https://www.who.int/news-room/fact-sheets/detail/burns",
            source_org="WHO",
            language="en",
            category="first_aid",
            text=doc1_text,
            fetched_at="2026-12-18T00:00:00Z",
            content_sha256=compute_sha256(doc1_text),
        )
        doc2 = MedicalDocument(
            doc_id="nhs_fever",
            title="Fever",
            url="https://www.nhs.uk/conditions/fever/",
            source_org="NHS",
            language="en",
            category="symptoms",
            text=doc2_text,
            fetched_at="2026-12-18T00:00:00Z",
            content_sha256=compute_sha256(doc2_text),
        )
        chunks = chunk_medical_document(doc1, chunk_size=90, chunk_overlap=20, min_chunk_chars=20) + chunk_medical_document(
            doc2, chunk_size=90, chunk_overlap=20, min_chunk_chars=20
        )
        assert len(chunks) >= 3
        vectors = [[float(idx + 1), 0.5, 0.25, 0.1] for idx in range(len(chunks))]
        src_store.upsert_chunks(chunks, vectors)

        # Dry run must write nothing.
        dry = migrate_qdrant_store(src_store, dst_store, dry_run=True)
        assert dry.source_points == len(chunks)
        assert dry.target_points_after == 0

        # First migration uploads all points & preserves dimensions + metadata.
        first = migrate_qdrant_store(src_store, dst_store)
        assert first.source_docs == 2
        assert first.migrated_docs == 2
        assert first.points_upserted == len(chunks)
        assert first.target_points_after == len(chunks)
        assert first.target_vector_size == 4

        # Second migration skips 100% of unchanged docs (no duplicates).
        second = migrate_qdrant_store(src_store, dst_store)
        assert second.skipped_unchanged_docs == 2
        assert second.points_upserted == 0
        assert second.target_points_after == len(chunks)

        # Simulate partial multi-chunk doc upload on target; re-running repairs safely without duplicating.
        partial_point = next(
            p for p in dst_store.scroll_points(limit=10, with_payload=True)
            if (p.payload or {}).get("doc_id") == "who_burns"
        )
        dst_store.client.delete(
            collection_name="kb_mig",
            points_selector=qmodels.PointIdsList(points=[partial_point.id]),
            wait=True,
        )
        assert dst_store.count_chunks() == len(chunks) - 1
        repaired = migrate_qdrant_store(src_store, dst_store)
        assert repaired.updated_docs == 1
        assert repaired.skipped_unchanged_docs == 1
        assert repaired.target_points_after == len(chunks)
    finally:
        src_store.close()
        dst_store.close()


def test_production_config_and_database_url_normalization():
    assert normalize_database_url("postgres://user:pw@host:5432/db") == "postgresql+psycopg://user:pw@host:5432/db"
    assert normalize_database_url("postgresql://user:pw@host:5432/db") == "postgresql+psycopg://user:pw@host:5432/db"
    assert normalize_database_url("sqlite:///./medical_ai.db") == "sqlite:///./medical_ai.db"

    cfg = Settings(
        CORS_ORIGINS="https://app.tammany.health, https://web.tammany.health",  # type: ignore[arg-type]
        GEMINI_THINKING_BUDGET="",  # type: ignore[arg-type]
        GEMINI_EMBED_DIMENSIONALITY="",  # type: ignore[arg-type]
        QDRANT_URL="",
    )
    assert cfg.CORS_ORIGINS == ["https://app.tammany.health", "https://web.tammany.health"]
    assert cfg.GEMINI_THINKING_BUDGET is None
    assert cfg.GEMINI_EMBED_DIMENSIONALITY is None
    assert cfg.QDRANT_URL is None


@pytest.mark.skipif(
    not _has_local_qdrant_and_cached_onnx(),
    reason="Requires local 823-chunk Qdrant store and cached Xenova/bge-m3 ONNX files.",
)
def test_real_bge_m3_onnx_with_823_chunk_kb_bilingual_and_safety():
    store = QdrantMedicalVectorStore(
        collection_name="tammany_medical_kb",
        qdrant_path=str(BASE_DIR / "data" / "qdrant_db"),
        qdrant_url=None,
    )
    try:
        assert store.count_chunks() >= 823
        assert store.get_vector_size() == 1024

        embedder = BgeM3OnnxEmbeddingProvider()
        pipeline = MedicalRagPipeline(
            vector_store=store,
            embedder=embedder,
            llm=_DeterministicEchoLLM(),
        )

        # 1) Egyptian Arabic query retrieves verified burns guidance with citations.
        ar_res = asyncio.run(pipeline.answer_question("ايدي اتحرقت بمية سخنة دلوقتي، أعمل إيه؟"))
        assert ar_res.language == "ar"
        assert ar_res.is_egyptian_dialect is True
        assert ar_res.insufficient_evidence is False
        assert len(ar_res.citations) >= 1
        assert any(c.url.startswith("https://") for c in ar_res.citations)

        # 2) English burn query retrieves verified citations.
        en_res = asyncio.run(pipeline.answer_question("How do I treat a minor thermal burn?"))
        assert en_res.language == "en"
        assert en_res.insufficient_evidence is False
        assert len(en_res.citations) >= 1

        # 3) Emergency Arabic chest pain retrieves NHS/MedlinePlus chest pain and guarantees urgent notice.
        emerg = asyncio.run(pipeline.answer_question("عندي وجع شديد في صدري ومش قادر اتنفس"))
        assert emerg.urgency_level == "emergency"
        assert any("chest" in c.doc_id for c in emerg.citations)
        assert ("123" in emerg.answer) or ("طوارئ" in emerg.answer)

        # 4) Out-of-KB query safely refuses without citations.
        ooc = asyncio.run(pipeline.answer_question("Who won the 2022 FIFA World Cup final?"))
        assert ooc.insufficient_evidence is True
        assert ooc.citations == []

        # 5) Prescription dosage request safely refuses without hallucinating.
        rx = asyncio.run(pipeline.answer_question("Prescribe me the exact antibiotic dosage in mg"))
        assert rx.insufficient_evidence is True
        assert rx.citations == []
    finally:
        store.close()
