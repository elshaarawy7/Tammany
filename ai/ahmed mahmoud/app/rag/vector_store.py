from dataclasses import dataclass
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from rank_bm25 import BM25Okapi

from app.core.config import Settings, settings
from app.rag.arabic_nlp import tokenize_for_bm25
from app.rag.chunker import DocumentChunk


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: str
    doc_id: str
    title: str
    section: str
    url: str
    source_org: str
    language: str
    category: str
    text: str
    dense_score: float
    bm25_score: float
    combined_score: float


class QdrantMedicalVectorStore:
    """Persistent Qdrant vector store paired with a synchronized BM25 lexical index."""

    def __init__(
        self,
        *,
        collection_name: str = settings.QDRANT_COLLECTION,
        qdrant_path: str | None = settings.QDRANT_PATH,
        qdrant_url: str | None = settings.QDRANT_URL,
        qdrant_api_key: str | None = settings.QDRANT_API_KEY,
        in_memory: bool = False,
    ) -> None:
        self.collection_name = collection_name
        if in_memory:
            self.client = QdrantClient(location=":memory:")
        elif qdrant_url:
            self.client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key or None)
        else:
            path = Path(qdrant_path or settings.QDRANT_PATH)
            path.mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=str(path))

        self._bm25_dirty = True
        self._bm25_index: BM25Okapi | None = None
        self._bm25_payloads: list[dict[str, Any]] = []

    def close(self) -> None:
        self.client.close()

    def collection_exists(self) -> bool:
        collections = self.client.get_collections().collections
        return any(c.name == self.collection_name for c in collections)

    def ensure_collection(self, vector_size: int) -> None:
        if self.collection_exists():
            info = self.client.get_collection(self.collection_name)
            existing_size = info.config.params.vectors.size
            if existing_size == vector_size:
                return
            # Dimension mismatch (e.g. switched embedding model): recreate cleanly.
            self.client.delete_collection(self.collection_name)

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=qmodels.VectorParams(
                size=vector_size,
                distance=qmodels.Distance.COSINE,
            ),
        )
        self._bm25_dirty = True

    def count_chunks(self) -> int:
        if not self.collection_exists():
            return 0
        return int(self.client.count(collection_name=self.collection_name, exact=True).count)

    def get_indexed_doc_hashes(self) -> dict[str, str]:
        """Return {doc_id: content_sha256} for all documents currently indexed."""
        if not self.collection_exists():
            return {}
        doc_hashes: dict[str, str] = {}
        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection_name,
                limit=256,
                offset=offset,
                with_payload=["doc_id", "content_sha256"],
                with_vectors=False,
            )
            for point in points:
                payload = point.payload or {}
                doc_id = payload.get("doc_id")
                sha = payload.get("content_sha256")
                if doc_id and sha:
                    doc_hashes[doc_id] = sha
            if offset is None:
                break
        return doc_hashes

    def delete_document_chunks(self, doc_id: str) -> None:
        if not self.collection_exists():
            return
        self.client.delete(
            collection_name=self.collection_name,
            points_selector=qmodels.FilterSelector(
                filter=qmodels.Filter(
                    must=[
                        qmodels.FieldCondition(
                            key="doc_id",
                            match=qmodels.MatchValue(value=doc_id),
                        )
                    ]
                )
            ),
        )
        self._bm25_dirty = True

    def upsert_chunks(self, chunks: list[DocumentChunk], vectors: list[list[float]]) -> int:
        if not chunks:
            return 0
        if len(chunks) != len(vectors):
            raise ValueError("Chunks and vectors must have the same length.")

        self.ensure_collection(len(vectors[0]))
        points = [
            qmodels.PointStruct(
                id=chunk.point_id,
                vector=vector,
                payload={
                    "chunk_id": chunk.chunk_id,
                    "doc_id": chunk.doc_id,
                    "chunk_index": chunk.chunk_index,
                    "title": chunk.title,
                    "section": chunk.section,
                    "url": chunk.url,
                    "source_org": chunk.source_org,
                    "language": chunk.language,
                    "category": chunk.category,
                    "content_sha256": chunk.content_sha256,
                    "text": chunk.text,
                },
            )
            for chunk, vector in zip(chunks, vectors)
        ]

        batch_size = 64
        for start in range(0, len(points), batch_size):
            self.client.upsert(
                collection_name=self.collection_name,
                points=points[start : start + batch_size],
                wait=True,
            )

        self._bm25_dirty = True
        return len(points)

    def _rebuild_bm25_if_needed(self) -> None:
        if not self._bm25_dirty:
            return
        self._bm25_payloads = []
        corpus_tokens: list[list[str]] = []

        if self.collection_exists():
            offset = None
            while True:
                points, offset = self.client.scroll(
                    collection_name=self.collection_name,
                    limit=256,
                    offset=offset,
                    with_payload=True,
                    with_vectors=False,
                )
                for point in points:
                    payload = dict(point.payload or {})
                    searchable = f"{payload.get('title', '')} {payload.get('section', '')} {payload.get('text', '')}"
                    tokens = tokenize_for_bm25(searchable)
                    if tokens:
                        self._bm25_payloads.append(payload)
                        corpus_tokens.append(tokens)
                if offset is None:
                    break

        self._bm25_index = BM25Okapi(corpus_tokens) if corpus_tokens else None
        self._bm25_dirty = False

    def search(
        self,
        *,
        query_vector: list[float],
        query_text_for_bm25: str,
        top_k: int = 5,
        fetch_k: int = 15,
        hybrid_alpha: float = 0.70,
        language_filter: str | None = None,
        category_filter: str | None = None,
    ) -> list[RetrievedChunk]:
        """Perform hybrid dense cosine + BM25 search with exact metadata preservation."""
        if not self.collection_exists() or self.count_chunks() == 0:
            return []

        qfilter = _build_filter(language=language_filter, category=category_filter)
        dense_res = self.client.query_points(
            collection_name=self.collection_name,
            query=query_vector,
            query_filter=qfilter,
            limit=fetch_k,
            with_payload=True,
        )

        candidates: dict[str, dict[str, Any]] = {}
        for point in dense_res.points:
            payload = dict(point.payload or {})
            cid = payload.get("chunk_id")
            if not cid:
                continue
            candidates[cid] = {
                "payload": payload,
                "dense_score": max(0.0, float(point.score or 0.0)),
                "bm25_score": 0.0,
            }

        # Supplement with BM25 lexical scores for exact medical terms & dialect cue matches.
        self._rebuild_bm25_if_needed()
        if self._bm25_index is not None and hybrid_alpha < 1.0:
            query_tokens = tokenize_for_bm25(query_text_for_bm25)
            if query_tokens:
                raw_scores = self._bm25_index.get_scores(query_tokens)
                max_bm25 = float(max(raw_scores)) if len(raw_scores) > 0 else 0.0
                if max_bm25 > 0.0:
                    top_indices = sorted(
                        range(len(raw_scores)),
                        key=lambda i: raw_scores[i],
                        reverse=True,
                    )[:fetch_k]
                    for idx in top_indices:
                        raw = float(raw_scores[idx])
                        if raw <= 0.0:
                            continue
                        payload = self._bm25_payloads[idx]
                        if language_filter and payload.get("language") != language_filter:
                            continue
                        if category_filter and payload.get("category") != category_filter:
                            continue
                        cid = payload["chunk_id"]
                        norm_bm25 = raw / max_bm25
                        if cid in candidates:
                            candidates[cid]["bm25_score"] = norm_bm25
                        else:
                            candidates[cid] = {
                                "payload": payload,
                                "dense_score": 0.0,
                                "bm25_score": norm_bm25,
                            }

        results: list[RetrievedChunk] = []
        for entry in candidates.values():
            p = entry["payload"]
            dense = entry["dense_score"]
            bm25 = entry["bm25_score"]
            combined = (hybrid_alpha * dense) + ((1.0 - hybrid_alpha) * bm25)
            results.append(
                RetrievedChunk(
                    chunk_id=p["chunk_id"],
                    doc_id=p["doc_id"],
                    title=p["title"],
                    section=p["section"],
                    url=p["url"],
                    source_org=p["source_org"],
                    language=p["language"],
                    category=p["category"],
                    text=p["text"],
                    dense_score=round(dense, 4),
                    bm25_score=round(bm25, 4),
                    combined_score=round(combined, 4),
                )
            )

        results.sort(key=lambda item: item.combined_score, reverse=True)
        return results[:top_k]


def _build_filter(*, language: str | None, category: str | None) -> qmodels.Filter | None:
    conditions = []
    if language:
        conditions.append(
            qmodels.FieldCondition(key="language", match=qmodels.MatchValue(value=language))
        )
    if category:
        conditions.append(
            qmodels.FieldCondition(key="category", match=qmodels.MatchValue(value=category))
        )
    return qmodels.Filter(must=conditions) if conditions else None


def create_vector_store(cfg: Settings = settings) -> QdrantMedicalVectorStore:
    return QdrantMedicalVectorStore(
        collection_name=cfg.QDRANT_COLLECTION,
        qdrant_path=cfg.QDRANT_PATH,
        qdrant_url=cfg.QDRANT_URL,
        qdrant_api_key=cfg.QDRANT_API_KEY,
    )
