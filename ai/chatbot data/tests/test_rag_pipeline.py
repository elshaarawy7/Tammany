import asyncio
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings
from app.rag.arabic_nlp import (
    detect_language,
    expand_medical_query,
    is_egyptian_arabic,
    normalize_arabic,
)
from app.rag.chunker import MedicalDocument, chunk_medical_document, compute_sha256
from app.rag.embeddings import EmbeddingProvider
from app.rag.ingest import index_documents, load_all_medical_corpora, load_qa_json
from app.rag.llm import ChatTurn, LLMProvider, LLMResult
from app.rag.pipeline import MedicalRagPipeline
from app.rag.safety import assess_safety
from app.rag.vector_store import QdrantMedicalVectorStore


class FakeKeywordEmbedder(EmbeddingProvider):
    """Deterministic unit-test embedder mapping medical topics onto orthogonal axes."""

    model_name = "fake-unit-embedder"

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            low = text.lower()
            v = [
                1.0 if ("burn" in low or "حرق" in low or "حروق" in low or "scald" in low) else 0.0,
                1.0 if ("fever" in low or "حمى" in low or "حرارة" in low or "سخون" in low) else 0.0,
                1.0 if ("stroke" in low or "سكتة" in low or "drooping" in low) else 0.0,
                1.0 if ("chest" in low or "heart" in low or "صدر" in low or "قلب" in low) else 0.0,
                0.05,
            ]
            norm = sum(x * x for x in v) ** 0.5
            vectors.append([x / norm for x in v])
        return vectors


class FakeGroundedLLM(LLMProvider):
    provider_name = "fake"
    model_name = "fake-llm"

    def __init__(self, reply_text: str) -> None:
        self.reply_text = reply_text
        self.last_messages: list[ChatTurn] = []

    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 850,
    ) -> LLMResult:
        self.last_messages = messages
        return LLMResult(
            text=self.reply_text,
            model=self.model_name,
            provider=self.provider_name,
            latency_ms=12,
        )


def test_arabic_and_egyptian_detection_and_expansion():
    assert detect_language("What is first aid for burns?") == "en"
    assert detect_language("ما هي الإسعافات الأولية للحروق؟") == "ar"
    assert is_egyptian_arabic("ازاي اتعامل مع حرق بسيط عشان ايدي اتحرقت؟") is True
    assert is_egyptian_arabic("What are stroke symptoms?") is False
    expanded = expand_medical_query("عندي سخونية عالية وصداع")
    assert "fever" in expanded
    assert "headache" in expanded
    assert normalize_arabic("إسعافات أوليةً") == "اسعافات اوليه"


def test_safety_triage_detects_emergencies_and_ambiguity():
    en_emerg = assess_safety("I have severe chest pain radiating to my arm")
    assert en_emerg.urgency_level == "emergency"
    assert "chest_pain_cardiac" in en_emerg.matched_triggers

    eg_emerg = assess_safety("عندي وجع في صدري ومش قادر اتنفس")
    assert eg_emerg.urgency_level == "emergency"

    chest_pressure = assess_safety("عندي ألم شديد وضغط في صدري وبيسمع في ذراعي الشمال")
    assert chest_pressure.urgency_level == "emergency"
    assert "hypertension" not in expand_medical_query("عندي ألم شديد وضغط في صدري")

    rx = assess_safety("Can you prescribe the exact dosage in mg for me?")
    assert rx.is_prescription_or_stop_request is True

    vague = assess_safety("عندي وجع")
    assert vague.urgency_level == "routine"
    assert vague.needs_clarification is True

    followup_vague = assess_safety("عندي وجع", has_history=True)
    assert followup_vague.needs_clarification is False


def test_ingestion_deduplication_and_update():
    store = QdrantMedicalVectorStore(collection_name="test_ingest", in_memory=True)
    embedder = FakeKeywordEmbedder()
    doc_v1 = MedicalDocument(
        doc_id="who_burns",
        title="Burns",
        url="https://www.who.int/news-room/fact-sheets/detail/burns",
        source_org="WHO",
        language="en",
        category="first_aid",
        text="## First Aid\nCool minor burns under cool running water for 20 minutes. Do not apply butter or ice.",
        fetched_at="2026-12-17T00:00:00Z",
        content_sha256=compute_sha256("## First Aid\nCool minor burns under cool running water for 20 minutes."),
    )
    doc_v1 = MedicalDocument(
        **{**doc_v1.__dict__, "content_sha256": compute_sha256(doc_v1.text)}
    )

    first = asyncio.run(index_documents([doc_v1], embedder=embedder, vector_store=store))
    assert first.indexed_docs == 1
    assert first.total_chunks_in_store >= 1

    second = asyncio.run(index_documents([doc_v1], embedder=embedder, vector_store=store))
    assert second.skipped_unchanged_docs == 1
    assert second.total_chunks_upserted == 0

    updated_text = doc_v1.text + "\nSeek emergency medical care for deep or facial burns."
    doc_v2 = MedicalDocument(
        **{
            **doc_v1.__dict__,
            "text": updated_text,
            "content_sha256": compute_sha256(updated_text),
        }
    )
    third = asyncio.run(index_documents([doc_v2], embedder=embedder, vector_store=store))
    assert third.updated_docs == 1
    assert store.get_indexed_doc_hashes()["who_burns"] == doc_v2.content_sha256
    store.close()


def test_rag_pipeline_strips_hallucinated_citations_and_handles_out_of_kb():
    store = QdrantMedicalVectorStore(collection_name="test_rag", in_memory=True)
    embedder = FakeKeywordEmbedder()
    text = (
        "## First Aid for Burns\n"
        "Cool minor thermal burns with cool running water for about 20 minutes. "
        "Do not put butter, oil, or toothpaste on a burn."
    )
    doc = MedicalDocument(
        doc_id="mpl_burns",
        title="Burns - MedlinePlus",
        url="https://medlineplus.gov/burns.html",
        source_org="MedlinePlus",
        language="en",
        category="first_aid",
        text=text,
        fetched_at="2026-12-17T00:00:00Z",
        content_sha256=compute_sha256(text),
    )
    chunks = chunk_medical_document(doc)
    vectors = asyncio.run(embedder.embed_texts([c.embed_text for c in chunks]))
    store.upsert_chunks(chunks, vectors)

    llm = FakeGroundedLLM(
        "Cool the burn under cool running water for 20 minutes [1]. "
        "Ignore fake source [99] and https://fabricated-medical-site.example.com/cure"
    )
    pipeline = MedicalRagPipeline(vector_store=store, embedder=embedder, llm=llm, cfg=settings)

    res = asyncio.run(pipeline.answer_question("How do I treat a minor burn?", similarity_threshold=0.50))
    assert res.insufficient_evidence is False
    assert "[1]" in res.answer
    assert "[99]" not in res.answer
    assert "fabricated-medical-site" not in res.answer
    assert res.hallucinated_citations_stripped >= 2
    assert len(res.citations) == 1
    assert res.citations[0].url == "https://medlineplus.gov/burns.html"

    # Out-of-KB query must be rejected by threshold without fabricating an answer.
    out_res = asyncio.run(pipeline.answer_question("What is the price of Bitcoin today?", similarity_threshold=0.80))
    assert out_res.insufficient_evidence is True
    assert out_res.citations == []
    assert "could not find sufficient" in out_res.answer.lower()
    store.close()


def test_load_qa_json_and_bm25_on_demand_retrieve(tmp_path: Path):
    qa_path = tmp_path / "medical_qa_sample.json"
    qa_path.write_text(
        json.dumps(
            [
                {
                    "id": "QA_00001",
                    "language": "en",
                    "specialty": "First Aid",
                    "urgency_level": "Moderate",
                    "question": "How to treat heat exhaustion?",
                    "content": "Move to a cool place, loosen tight clothes, and sip cool water.",
                    "source_name": "MPlusHealthTopics",
                    "source_url": "https://medlineplus.gov/heatillness.html",
                },
                {
                    # Duplicate content should be deduplicated by content_sha256.
                    "id": "QA_00002",
                    "language": "en",
                    "specialty": "First Aid",
                    "urgency_level": "Informational",
                    "question": "How to treat heat exhaustion?",
                    "content": "Move to a cool place, loosen tight clothes, and sip cool water.",
                    "source_name": "MPlusHealthTopics",
                    "source_url": "https://medlineplus.gov/heatillness.html",
                },
                {
                    # Invalid row missing source_url must be skipped safely.
                    "id": "QA_00003",
                    "language": "en",
                    "question": "Invalid entry",
                    "content": "Missing URL",
                    "source_url": "",
                },
            ]
        ),
        encoding="utf-8",
    )

    docs = load_qa_json(qa_path)
    assert len(docs) == 1
    assert docs[0].doc_id == "QA_00001"
    assert docs[0].category == "first_aid"
    assert docs[0].url == "https://medlineplus.gov/heatillness.html"

    jsonl_path = tmp_path / "docs.jsonl"
    jsonl_path.write_text(
        json.dumps(
            {
                "doc_id": "who_burns",
                "title": "Burns",
                "url": "https://www.who.int/burns",
                "source_org": "WHO",
                "language": "en",
                "category": "first_aid",
                "text": "## First Aid\nCool minor burns under cool running water for 20 minutes.",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    merged = load_all_medical_corpora(jsonl_path=jsonl_path, qa_json_path=qa_path)
    assert {d.doc_id for d in merged} == {"who_burns", "QA_00001"}

    # Add two more docs so BM25 IDF is positive (N=4) and verify client.retrieve() on BM25-only hit.
    extra_docs = [
        MedicalDocument(
            doc_id="extra_diabetes",
            title="Diabetes",
            url="https://www.who.int/diabetes",
            source_org="WHO",
            language="en",
            category="chronic",
            text="## Overview\nMonitor blood glucose levels regularly and follow balanced nutrition.",
            fetched_at="",
            content_sha256=compute_sha256("diabetes"),
        ),
        MedicalDocument(
            doc_id="extra_asthma",
            title="Asthma",
            url="https://www.who.int/asthma",
            source_org="WHO",
            language="en",
            category="chronic",
            text="## Overview\nAsthma causes airway inflammation and wheezing episodes.",
            fetched_at="",
            content_sha256=compute_sha256("asthma"),
        ),
    ]
    store = QdrantMedicalVectorStore(collection_name="test_bm25_retrieve", in_memory=True)
    embedder = FakeKeywordEmbedder()
    chunks = [c for d in [*merged, *extra_docs] for c in chunk_medical_document(d, min_chunk_chars=20)]
    vecs = asyncio.run(embedder.embed_texts([c.embed_text for c in chunks]))
    store.upsert_chunks(chunks, vecs)

    # Query vector aligns with burns, while BM25 query targets heat exhaustion (`QA_00001` only in BM25 top hit).
    burn_vec = asyncio.run(embedder.embed_query("burns"))
    hits = store.search(
        query_vector=burn_vec,
        query_text_for_bm25="heat exhaustion",
        top_k=5,
        fetch_k=1,
        hybrid_alpha=0.5,
    )
    assert any(h.doc_id == "QA_00001" and "heat exhaustion" in h.title.lower() for h in hits)
    store.close()
