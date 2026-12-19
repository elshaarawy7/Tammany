from collections import defaultdict
from dataclasses import dataclass
from typing import Any

from qdrant_client.http import models as qmodels

from app.rag.vector_store import QdrantMedicalVectorStore


@dataclass(frozen=True)
class MigrationSummary:
    source_docs: int
    source_points: int
    vector_size: int
    skipped_unchanged_docs: int
    migrated_docs: int
    updated_docs: int
    points_upserted: int
    target_points_after: int
    target_docs_after: int
    target_vector_size: int | None


def _group_points_by_doc(
    points: list[Any],
) -> tuple[dict[str, list[Any]], dict[str, str], int]:
    """Group scrolled Qdrant points by doc_id and detect source vector dimensionality."""
    grouped: dict[str, list[Any]] = defaultdict(list)
    doc_hashes: dict[str, str] = {}
    vector_size = 0

    for point in points:
        payload = dict(point.payload or {})
        doc_id = str(payload.get("doc_id") or "")
        if not doc_id:
            continue
        grouped[doc_id].append(point)
        sha = str(payload.get("content_sha256") or "")
        if sha:
            doc_hashes[doc_id] = sha
        if vector_size == 0 and point.vector is not None:
            vec = point.vector
            if isinstance(vec, list):
                vector_size = len(vec)
            elif isinstance(vec, dict) and vec:
                first = next(iter(vec.values()))
                vector_size = len(first)

    return grouped, doc_hashes, vector_size


def _inspect_remote_docs(
    target_store: QdrantMedicalVectorStore,
) -> tuple[dict[str, str], dict[str, int]]:
    """Return remote {doc_id: sha256} and {doc_id: chunk_count} without pulling vectors."""
    hashes: dict[str, str] = {}
    counts: dict[str, int] = defaultdict(int)
    for point in target_store.scroll_points(
        limit=256,
        with_payload=["doc_id", "content_sha256"],
        with_vectors=False,
    ):
        payload = point.payload or {}
        doc_id = payload.get("doc_id")
        if not doc_id:
            continue
        counts[doc_id] += 1
        sha = payload.get("content_sha256")
        if sha:
            hashes[doc_id] = sha
    return hashes, dict(counts)


def migrate_qdrant_store(
    source_store: QdrantMedicalVectorStore,
    target_store: QdrantMedicalVectorStore,
    *,
    force: bool = False,
    batch_size: int = 64,
    dry_run: bool = False,
) -> MigrationSummary:
    """Safely migrate all vectors & metadata from source_store into target_store once without duplicates."""
    if not source_store.collection_exists():
        raise ValueError(
            f"Source Qdrant collection '{source_store.collection_name}' does not exist."
        )

    source_points = list(
        source_store.scroll_points(limit=256, with_payload=True, with_vectors=True)
    )
    if not source_points:
        raise ValueError(
            f"Source Qdrant collection '{source_store.collection_name}' has 0 points."
        )

    grouped_source, source_hashes, vector_size = _group_points_by_doc(source_points)
    if vector_size <= 0:
        raise ValueError("Could not determine vector dimensionality from source Qdrant points.")

    if force and not dry_run and target_store.collection_exists():
        target_store.client.delete_collection(target_store.collection_name)

    remote_hashes, remote_counts = (
        ({}, {}) if force else _inspect_remote_docs(target_store)
    )

    skipped_docs = 0
    migrated_docs = 0
    updated_docs = 0
    points_to_upsert: list[qmodels.PointStruct] = []

    for doc_id, doc_points in grouped_source.items():
        source_sha = source_hashes.get(doc_id, "")
        remote_count = remote_counts.get(doc_id, 0)
        remote_sha = remote_hashes.get(doc_id)

        if (
            not force
            and remote_count == len(doc_points)
            and (not source_sha or remote_sha == source_sha)
        ):
            skipped_docs += 1
            continue

        if remote_count > 0:
            if not dry_run:
                target_store.delete_document_chunks(doc_id)
            updated_docs += 1
        else:
            migrated_docs += 1

        for point in doc_points:
            points_to_upsert.append(
                qmodels.PointStruct(
                    id=point.id,
                    vector=point.vector,
                    payload=dict(point.payload or {}),
                )
            )

    points_upserted = 0
    if not dry_run:
        target_store.ensure_collection(vector_size)
        if points_to_upsert:
            points_upserted = target_store.upsert_raw_points(
                points_to_upsert,
                vector_size=vector_size,
                batch_size=batch_size,
            )

    final_hashes, _ = _inspect_remote_docs(target_store)
    target_count = target_store.count_chunks()
    target_dim = target_store.get_vector_size()

    return MigrationSummary(
        source_docs=len(grouped_source),
        source_points=len(source_points),
        vector_size=vector_size,
        skipped_unchanged_docs=skipped_docs,
        migrated_docs=migrated_docs,
        updated_docs=updated_docs,
        points_upserted=points_upserted,
        target_points_after=target_count,
        target_docs_after=len(final_hashes),
        target_vector_size=target_dim,
    )
