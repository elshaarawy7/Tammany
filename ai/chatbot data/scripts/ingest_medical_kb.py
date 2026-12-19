"""CLI for fetching official medical documents & QA JSON datasets and indexing into Qdrant.

Examples:
    python scripts/ingest_medical_kb.py --fetch-live
    python scripts/ingest_medical_kb.py --from-jsonl data/medical_kb/documents.jsonl
    python scripts/ingest_medical_kb.py --from-qa-json data/medical_kb/medical_qa_clean.json
    python scripts/ingest_medical_kb.py --include-qa-json --embed-provider ollama
    python scripts/ingest_medical_kb.py --sample-fallback
    python scripts/ingest_medical_kb.py --add-url https://medlineplus.gov/asthma.html --doc-id mpl_asthma --title "Asthma - MedlinePlus" --org MedlinePlus --lang en --category chronic
"""

import argparse
import asyncio
from datetime import datetime, timezone
from pathlib import Path
import sys
import time

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings
from app.rag.chunker import MedicalDocument, compute_sha256
from app.rag.embeddings import create_embedding_provider
from app.rag.ingest import (
    DEFAULT_CORPUS_PATH,
    DEFAULT_QA_CORPUS_PATH,
    SAMPLE_FALLBACK_PATH,
    fetch_official_corpus,
    index_documents,
    load_all_medical_corpora,
    load_documents_jsonl,
    load_qa_json,
    save_documents_jsonl,
)
from app.rag.text_cleaner import extract_medical_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Tammany Medical Knowledge Base Ingestion Pipeline")
    parser.add_argument("--fetch-live", action="store_true", help="Fetch verified official WHO/MedlinePlus/NHS/CDC pages")
    parser.add_argument("--from-jsonl", type=Path, help="Index documents from an existing JSONL corpus file")
    parser.add_argument("--from-qa-json", type=Path, help="Index structured medical Q&A JSON array (e.g. medical_qa_clean.json)")
    parser.add_argument(
        "--include-qa-json",
        action="store_true",
        help="Index both documents.jsonl and data/medical_kb/medical_qa_clean.json together",
    )
    parser.add_argument("--sample-fallback", action="store_true", help="Index clearly labeled offline sample fallback data")
    parser.add_argument("--add-url", type=str, help="Fetch and add/update a single official medical URL")
    parser.add_argument("--doc-id", type=str, help="Document ID when using --add-url")
    parser.add_argument("--title", type=str, help="Document title when using --add-url")
    parser.add_argument("--org", type=str, default="WHO", help="Source organization (WHO, MedlinePlus, NHS, CDC)")
    parser.add_argument("--lang", type=str, choices=["en", "ar"], default="en")
    parser.add_argument("--category", type=str, default="general")
    parser.add_argument("--limit", type=int, default=None, help="Optional max number of catalog sources or QA rows to process")
    parser.add_argument(
        "--embed-provider",
        type=str,
        default=None,
        help="Optional embedding provider override (e.g. ollama, bge_m3_onnx, huggingface, gemini)",
    )
    parser.add_argument("--batch-size", type=int, default=48, help="Chunk batch size for embedding & Qdrant upsert")
    parser.add_argument("--force-reindex", action="store_true", help="Drop and rebuild Qdrant collection")
    args = parser.parse_args()

    corpus_path = args.from_jsonl or DEFAULT_CORPUS_PATH

    if args.add_url:
        if not args.doc_id or not args.title:
            raise SystemExit("--doc-id and --title are required with --add-url")
        resp = httpx.get(args.add_url, follow_redirects=True, timeout=20.0)
        resp.raise_for_status()
        _, text = extract_medical_text(resp.text, args.org)
        new_doc = MedicalDocument(
            doc_id=args.doc_id,
            title=args.title,
            url=args.add_url,
            source_org=args.org,
            language=args.lang,
            category=args.category,
            text=text,
            fetched_at=datetime.now(timezone.utc).isoformat(),
            content_sha256=compute_sha256(text),
        )
        existing = [d for d in load_documents_jsonl(corpus_path) if d.doc_id != args.doc_id]
        existing.append(new_doc)
        save_documents_jsonl(existing, corpus_path)
        docs = [new_doc]
    elif args.sample_fallback:
        docs = load_documents_jsonl(SAMPLE_FALLBACK_PATH)
        print(f"[INFO] Loaded {len(docs)} clearly-labeled sample fallback documents from {SAMPLE_FALLBACK_PATH}")
    elif args.fetch_live:
        docs, failures = fetch_official_corpus(corpus_path, limit=args.limit)
        print(f"[INFO] Fetched {len(docs)} official medical documents to {corpus_path} (failures: {len(failures)})")
        for f in failures:
            print(f"  [WARN] {f}")
    elif args.from_qa_json is not None:
        docs = load_qa_json(args.from_qa_json)
        if args.limit is not None:
            docs = docs[: args.limit]
        print(f"[INFO] Loaded {len(docs)} unique QA documents from {args.from_qa_json}")
    elif args.include_qa_json:
        docs = load_all_medical_corpora(jsonl_path=corpus_path, qa_json_path=DEFAULT_QA_CORPUS_PATH)
        if args.limit is not None:
            docs = docs[: args.limit]
        print(f"[INFO] Loaded {len(docs)} merged documents from {corpus_path} + {DEFAULT_QA_CORPUS_PATH}")
    else:
        docs = load_documents_jsonl(corpus_path)
        if args.limit is not None:
            docs = docs[: args.limit]
        print(f"[INFO] Loaded {len(docs)} documents from {corpus_path}")

    if not docs:
        raise SystemExit("No documents available to index. Run with --fetch-live, --from-qa-json, or --sample-fallback.")

    embedder = create_embedding_provider(settings, provider_override=args.embed_provider)
    started = time.perf_counter()
    last_log = started

    def _on_progress(done_docs: int, total_docs: int, chunks_upserted: int) -> None:
        nonlocal last_log
        now = time.perf_counter()
        if done_docs == total_docs or (now - last_log) >= 5.0:
            elapsed = now - started
            rate = chunks_upserted / elapsed if elapsed > 0 else 0.0
            print(
                f"[PROGRESS] docs={done_docs}/{total_docs} chunks_upserted={chunks_upserted} "
                f"elapsed={elapsed:.1f}s rate={rate:.1f} chunks/s",
                flush=True,
            )
            last_log = now

    summary = asyncio.run(
        index_documents(
            docs,
            embedder=embedder,
            cfg=settings,
            force_reindex=args.force_reindex,
            batch_size=args.batch_size,
            progress_callback=_on_progress,
        )
    )
    print(
        "[DONE] Ingestion Summary:",
        f"docs={summary.fetched_docs}",
        f"new={summary.indexed_docs}",
        f"updated={summary.updated_docs}",
        f"skipped={summary.skipped_unchanged_docs}",
        f"chunks_upserted={summary.total_chunks_upserted}",
        f"total_chunks_in_qdrant={summary.total_chunks_in_store}",
    )


if __name__ == "__main__":
    main()
