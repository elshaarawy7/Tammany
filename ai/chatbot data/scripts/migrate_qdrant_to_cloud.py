"""One-time, idempotent migration script to upload Medical KB vectors to Qdrant Cloud.

Default mode preserves exact 1024-d bge-m3 embeddings, point IDs, and metadata from
the existing local Qdrant store (`QDRANT_PATH`) into Qdrant Cloud (`QDRANT_URL` +
`QDRANT_API_KEY`) without re-uploading unchanged documents or requiring Ollama.

Fallback mode (`--from-jsonl`) indexes `data/medical_kb/documents.jsonl` directly into
Qdrant Cloud using the configured embedding provider (`bge_m3_onnx` by default).

Examples:
    python scripts/migrate_qdrant_to_cloud.py
    python scripts/migrate_qdrant_to_cloud.py --dry-run
    python scripts/migrate_qdrant_to_cloud.py --from-jsonl data/medical_kb/documents.jsonl
    python scripts/migrate_qdrant_to_cloud.py --force
"""

import argparse
import asyncio
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.config import settings
from app.rag.ingest import (
    DEFAULT_CORPUS_PATH,
    DEFAULT_QA_CORPUS_PATH,
    index_documents,
    load_all_medical_corpora,
    load_documents_jsonl,
)
from app.rag.migrate import migrate_qdrant_store
from app.rag.vector_store import QdrantMedicalVectorStore


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Safely migrate Tammany Medical KB vectors to Qdrant Cloud (one-time, deduplicated)."
    )
    parser.add_argument(
        "--source-path",
        type=Path,
        default=Path(settings.QDRANT_PATH),
        help="Path to local source Qdrant directory (default: QDRANT_PATH).",
    )
    parser.add_argument(
        "--from-jsonl",
        type=Path,
        default=None,
        help="Optional JSONL corpus fallback if local Qdrant directory is unavailable.",
    )
    parser.add_argument(
        "--target-url",
        type=str,
        default=settings.QDRANT_URL,
        help="Target Qdrant Cloud URL (default: QDRANT_URL from .env).",
    )
    parser.add_argument(
        "--target-api-key",
        type=str,
        default=settings.QDRANT_API_KEY,
        help="Target Qdrant Cloud API key (default: QDRANT_API_KEY from .env).",
    )
    parser.add_argument(
        "--collection",
        type=str,
        default=settings.QDRANT_COLLECTION,
        help="Target Qdrant collection name (default: QDRANT_COLLECTION).",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=64,
        help="Upsert batch size (default: 64).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Drop and rebuild target Qdrant Cloud collection from scratch.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Inspect source and target without writing changes to Qdrant Cloud.",
    )
    args = parser.parse_args()

    target_url = (args.target_url or "").strip()
    if not target_url:
        raise SystemExit(
            "QDRANT_URL is required to migrate to Qdrant Cloud. "
            "Set QDRANT_URL and QDRANT_API_KEY in .env or pass --target-url / --target-api-key."
        )

    target_store = QdrantMedicalVectorStore(
        collection_name=args.collection,
        qdrant_url=target_url,
        qdrant_api_key=args.target_api_key,
        timeout=settings.QDRANT_TIMEOUT_SECONDS,
    )

    try:
        if args.from_jsonl is not None:
            corpus_path = args.from_jsonl or DEFAULT_CORPUS_PATH
            qa_path = DEFAULT_QA_CORPUS_PATH if DEFAULT_QA_CORPUS_PATH.exists() else None
            docs = load_all_medical_corpora(jsonl_path=corpus_path, qa_json_path=qa_path)
            if not docs:
                raise SystemExit(f"No documents found in {corpus_path}")
            if args.dry_run:
                remote_count = target_store.count_chunks()
                print(
                    f"[DRY RUN] Would index {len(docs)} documents from {corpus_path} "
                    f"into {args.collection} (currently {remote_count} chunks in Qdrant Cloud)."
                )
                return
            summary = asyncio.run(
                index_documents(
                    docs,
                    vector_store=target_store,
                    cfg=settings,
                    force_reindex=args.force,
                )
            )
            target_store.ensure_payload_indexes()
            print(
                "[DONE] JSONL -> Qdrant Cloud Migration:",
                f"docs={summary.fetched_docs}",
                f"new={summary.indexed_docs}",
                f"updated={summary.updated_docs}",
                f"skipped={summary.skipped_unchanged_docs}",
                f"chunks_upserted={summary.total_chunks_upserted}",
                f"target_chunks={summary.total_chunks_in_store}",
            )
            return

        source_store = QdrantMedicalVectorStore(
            collection_name=args.collection,
            qdrant_path=str(args.source_path),
            qdrant_url=None,
        )
        try:
            summary = migrate_qdrant_store(
                source_store,
                target_store,
                force=args.force,
                batch_size=args.batch_size,
                dry_run=args.dry_run,
            )
        finally:
            source_store.close()

        prefix = "[DRY RUN]" if args.dry_run else "[DONE]"
        print(
            f"{prefix} Qdrant Cloud Migration Summary:",
            f"source_docs={summary.source_docs}",
            f"source_points={summary.source_points}",
            f"vector_size={summary.vector_size}",
            f"new_docs={summary.migrated_docs}",
            f"updated_docs={summary.updated_docs}",
            f"skipped_unchanged={summary.skipped_unchanged_docs}",
            f"points_upserted={summary.points_upserted}",
            f"target_points_after={summary.target_points_after}",
            f"target_docs_after={summary.target_docs_after}",
            f"target_vector_size={summary.target_vector_size}",
        )
    finally:
        target_store.close()


if __name__ == "__main__":
    main()
