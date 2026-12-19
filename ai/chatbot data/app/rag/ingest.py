import asyncio
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re

import httpx

from app.core.config import BASE_DIR, Settings, settings
from app.rag.chunker import DocumentChunk, MedicalDocument, chunk_medical_document, compute_sha256
from app.rag.embeddings import EmbeddingProvider, create_embedding_provider
from app.rag.sources_catalog import MEDICAL_SOURCES_CATALOG, MedicalSourceSpec
from app.rag.text_cleaner import extract_medical_text
from app.rag.vector_store import QdrantMedicalVectorStore, create_vector_store

logger = logging.getLogger("tammany.ingest")

DEFAULT_CORPUS_PATH = BASE_DIR / "data" / "medical_kb" / "documents.jsonl"
DEFAULT_QA_CORPUS_PATH = BASE_DIR / "data" / "medical_kb" / "medical_qa_clean.json"
SAMPLE_FALLBACK_PATH = BASE_DIR / "data" / "medical_kb" / "sample_fallback.jsonl"

_WHITESPACE_RE = re.compile(r"\s+")

# Emergency / first-aid sources are indexed first so a partial index is already useful.
PRIORITY_SOURCES = ("WHO", "NHS", "CDC", "MedlinePlus", "MPlusHealthTopics")


@dataclass
class IngestionSummary:
    fetched_docs: int = 0
    failed_docs: int = 0
    indexed_docs: int = 0
    updated_docs: int = 0
    skipped_unchanged_docs: int = 0
    total_chunks_upserted: int = 0
    total_chunks_in_store: int = 0
    failures: list[str] | None = None


def _normalize_qa_category(raw_specialty: str | None) -> str:
    cleaned = (raw_specialty or "general").strip().lower()
    return re.sub(r"[^a-z0-9]+", "_", cleaned).strip("_") or "general"


def fetch_official_corpus(
    output_path: Path = DEFAULT_CORPUS_PATH,
    *,
    sources: tuple[MedicalSourceSpec, ...] = MEDICAL_SOURCES_CATALOG,
    limit: int | None = None,
    timeout: float = 20.0,
) -> tuple[list[MedicalDocument], list[str]]:
    """Fetch, clean, and persist official medical web pages with original URLs and hashes."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    selected = sources[:limit] if limit is not None else sources
    documents: list[MedicalDocument] = []
    failures: list[str] = []
    seen_urls: set[str] = set()

    headers = {
        "User-Agent": "TammanyMedicalRAG/1.0 (Educational Graduation Project; +https://github.com/elshaarawy7/Tammany)"
    }
    with httpx.Client(headers=headers, follow_redirects=True, timeout=timeout) as client:
        for spec in selected:
            if spec.url in seen_urls:
                continue
            seen_urls.add(spec.url)
            try:
                resp = client.get(spec.url)
                resp.raise_for_status()
                extracted_title, cleaned_text = extract_medical_text(resp.text, spec.source_org)
                if len(cleaned_text) < 120:
                    failures.append(f"{spec.doc_id}: extracted text too short ({len(cleaned_text)} chars)")
                    continue
                doc = MedicalDocument(
                    doc_id=spec.doc_id,
                    title=spec.title or extracted_title,
                    url=spec.url,
                    source_org=spec.source_org,
                    language=spec.language,
                    category=spec.category,
                    text=cleaned_text,
                    fetched_at=datetime.now(timezone.utc).isoformat(),
                    content_sha256=compute_sha256(cleaned_text),
                )
                documents.append(doc)
            except Exception as exc:  # noqa: BLE001
                failures.append(f"{spec.doc_id} ({spec.url}): {exc}")

    save_documents_jsonl(documents, output_path)
    return documents, failures


def save_documents_jsonl(documents: list[MedicalDocument], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for doc in documents:
            handle.write(json.dumps(asdict(doc), ensure_ascii=False) + "\n")


def load_documents_jsonl(path: Path) -> list[MedicalDocument]:
    if not path.exists():
        return []
    docs: list[MedicalDocument] = []
    seen_doc_ids: set[str] = set()
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            doc_id = row["doc_id"]
            if doc_id in seen_doc_ids:
                continue
            seen_doc_ids.add(doc_id)
            text = row["text"]
            docs.append(
                MedicalDocument(
                    doc_id=doc_id,
                    title=row["title"],
                    url=row["url"],
                    source_org=row["source_org"],
                    language=row["language"],
                    category=row["category"],
                    text=text,
                    fetched_at=row.get("fetched_at", ""),
                    content_sha256=row.get("content_sha256") or compute_sha256(text),
                )
            )
    return docs


def load_qa_json(path: Path = DEFAULT_QA_CORPUS_PATH) -> list[MedicalDocument]:
    """Load structured medical Q&A JSON arrays into deduplicated MedicalDocument records."""
    if not path.exists():
        return []
    raw_items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw_items, list):
        raise ValueError(f"Expected JSON array in {path}")

    docs: list[MedicalDocument] = []
    seen_doc_ids: set[str] = set()
    seen_hashes: set[str] = set()

    for idx, item in enumerate(raw_items, start=1):
        if not isinstance(item, dict):
            continue
        doc_id = str(item.get("id") or item.get("doc_id") or f"QA_{idx:05d}").strip()
        question = _WHITESPACE_RE.sub(" ", str(item.get("question") or item.get("title") or "")).strip()
        content = _WHITESPACE_RE.sub(" ", str(item.get("content") or item.get("answer") or "")).strip()
        source_url = str(item.get("source_url") or item.get("url") or "").strip()
        source_org = str(item.get("source_name") or item.get("source_org") or "MedicalKB").strip()
        language = str(item.get("language") or "en").strip().lower()
        category = _normalize_qa_category(item.get("specialty") or item.get("category"))

        if not doc_id or not question or not content or not source_url:
            continue
        if doc_id in seen_doc_ids:
            continue

        body_text = f"## {question}\n\n{content}"
        content_hash = compute_sha256(body_text)
        if content_hash in seen_hashes:
            continue

        seen_doc_ids.add(doc_id)
        seen_hashes.add(content_hash)
        docs.append(
            MedicalDocument(
                doc_id=doc_id,
                title=question,
                url=source_url,
                source_org=source_org,
                language="ar" if language == "ar" else "en",
                category=category,
                text=body_text,
                fetched_at=str(item.get("fetched_at") or ""),
                content_sha256=content_hash,
            )
        )
    return docs


def load_all_medical_corpora(
    *,
    jsonl_path: Path = DEFAULT_CORPUS_PATH,
    qa_json_path: Path | None = DEFAULT_QA_CORPUS_PATH,
) -> list[MedicalDocument]:
    """Load curated JSONL corpus and optional QA JSON corpus without duplicate doc_ids/hashes."""
    merged: list[MedicalDocument] = []
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()

    for doc in load_documents_jsonl(jsonl_path):
        if doc.doc_id not in seen_ids and doc.content_sha256 not in seen_hashes:
            seen_ids.add(doc.doc_id)
            seen_hashes.add(doc.content_sha256)
            merged.append(doc)

    if qa_json_path is not None and qa_json_path.exists():
        for doc in load_qa_json(qa_json_path):
            if doc.doc_id not in seen_ids and doc.content_sha256 not in seen_hashes:
                seen_ids.add(doc.doc_id)
                seen_hashes.add(doc.content_sha256)
                merged.append(doc)

    return merged


async def _flush_chunk_batch(
    batch: list[DocumentChunk],
    *,
    embedder: EmbeddingProvider,
    store: QdrantMedicalVectorStore,
) -> int:
    if not batch:
        return 0
    try:
        vectors = await embedder.embed_texts([chunk.embed_text for chunk in batch])
    except Exception:
        for doc_id in {chunk.doc_id for chunk in batch}:
            store.delete_document_chunks(doc_id)
        raise
    return store.upsert_chunks(batch, vectors)


async def index_documents(
    documents: list[MedicalDocument],
    *,
    embedder: EmbeddingProvider | None = None,
    vector_store: QdrantMedicalVectorStore | None = None,
    cfg: Settings = settings,
    force_reindex: bool = False,
    batch_size: int = 48,
    progress_callback: Callable[[int, int, int], None] | None = None,
) -> IngestionSummary:
    """Chunk, embed, deduplicate, and upsert medical documents into Qdrant cleanly in doc-atomic batches."""
    own_store = vector_store is None
    store = vector_store or create_vector_store(cfg)
    emb = embedder or create_embedding_provider(cfg)
    summary = IngestionSummary(fetched_docs=len(documents), failures=[])

    try:
        if force_reindex and store.collection_exists():
            store.client.delete_collection(store.collection_name)

        existing_hashes, existing_counts = (
            ({}, {}) if force_reindex else store.get_indexed_doc_stats()
        )

        pending_chunks: list[DocumentChunk] = []
        processed_docs = 0

        for doc in documents:
            processed_docs += 1
            doc_chunks = chunk_medical_document(doc)
            existing_sha = existing_hashes.get(doc.doc_id)
            existing_count = existing_counts.get(doc.doc_id, 0)

            if existing_sha == doc.content_sha256 and existing_count == len(doc_chunks):
                summary.skipped_unchanged_docs += 1
                continue

            if existing_count > 0:
                store.delete_document_chunks(doc.doc_id)
                summary.updated_docs += 1
            else:
                summary.indexed_docs += 1

            pending_chunks.extend(doc_chunks)

            if len(pending_chunks) >= batch_size:
                summary.total_chunks_upserted += await _flush_chunk_batch(
                    pending_chunks,
                    embedder=emb,
                    store=store,
                )
                pending_chunks.clear()
                if progress_callback is not None:
                    progress_callback(processed_docs, len(documents), summary.total_chunks_upserted)

        if pending_chunks:
            summary.total_chunks_upserted += await _flush_chunk_batch(
                pending_chunks,
                embedder=emb,
                store=store,
            )
            pending_chunks.clear()
            if progress_callback is not None:
                progress_callback(processed_docs, len(documents), summary.total_chunks_upserted)

        summary.total_chunks_in_store = store.count_chunks()
        return summary
    finally:
        if own_store:
            store.close()


def prioritise_documents(documents: list[MedicalDocument]) -> list[MedicalDocument]:
    rank = {name: index for index, name in enumerate(PRIORITY_SOURCES)}
    return sorted(documents, key=lambda doc: rank.get(doc.source_org, len(rank)))


async def ensure_corpus_indexed(
    *,
    embedder: EmbeddingProvider,
    vector_store: QdrantMedicalVectorStore,
    corpus_path: Path = DEFAULT_CORPUS_PATH,
    cfg: Settings = settings,
    max_rounds: int = 60,
    retry_delay_seconds: float = 300.0,
) -> IngestionSummary | None:
    """Index the bundled corpus into an already-open vector store cleanly with rate-limit retries."""
    try:
        docs = load_documents_jsonl(corpus_path)
    except Exception:
        logger.exception("Auto-ingest failed: could not read %s", corpus_path)
        return None
    if not docs:
        logger.warning("Auto-ingest skipped: no documents found at %s", corpus_path)
        return None

    docs = prioritise_documents(docs)
    logger.info("Auto-ingest started: %d documents", len(docs))
    for round_no in range(1, max_rounds + 1):
        try:
            summary = await index_documents(
                docs, embedder=embedder, vector_store=vector_store, cfg=cfg
            )
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Auto-ingest round %d/%d failed", round_no, max_rounds)
            if round_no == max_rounds:
                break
            logger.warning(
                "Auto-ingest paused; continuing in %.0f seconds (indexed chunks so far: %s)",
                retry_delay_seconds,
                _safe_count(vector_store),
            )
            await asyncio.sleep(retry_delay_seconds)
            continue
        logger.info(
            "Auto-ingest finished: new=%d updated=%d skipped=%d chunks_in_store=%d",
            summary.indexed_docs,
            summary.updated_docs,
            summary.skipped_unchanged_docs,
            summary.total_chunks_in_store,
        )
        return summary
    logger.error("Auto-ingest gave up after %d rounds; it will continue on the next restart", max_rounds)
    return None


def _safe_count(vector_store: QdrantMedicalVectorStore) -> int | str:
    try:
        return vector_store.count_chunks()
    except Exception:
        return "unknown"
