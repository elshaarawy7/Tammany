from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from rank_bm25 import BM25Okapi

from app.core.config import Settings, settings
from app.core.error_handler import ApiError
from app.rag.arabic_nlp import tokenize_for_bm25
from app.rag.chunker import DocumentChunk

_REMOTE_KEYWORD_INDEX_FIELDS = ("doc_id", "language", "category", "source_org", "content_sha256")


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
    """Qdrant vector store (Qdrant Cloud or local disk) synchronized with BM25 lexical search."""

    def __init__(
        self,
        *,
        collection_name: str = settings.QDRANT_COLLECTION,
        qdrant_path: str | None = settings.QDRANT_PATH,
        qdrant_url: str | None = settings.QDRANT_URL,
        qdrant_api_key: str | None = settings.QDRANT_API_KEY,
        timeout: float = settings.QDRANT_TIMEOUT_SECONDS,
        in_memory: bool = False,
        client: QdrantClient | None = None,
    ) -> None:
        self.collection_name = collection_name
        self.qdrant_url = (qdrant_url or "").strip() or None
        self.is_remote = bool(self.qdrant_url) and not in_memory

        if client is not None:
            self.client = client
        elif in_memory:
            self.client = QdrantClient(location=":memory:")
        elif self.qdrant_url:
            api_key = (qdrant_api_key or "").strip() or None
            if "cloud.qdrant.io" in self.qdrant_url.lower() and not api_key:
                raise ApiError(
                    503,
                    "VECTOR_DB_CONFIG_ERROR",
                    "QDRANT_API_KEY is required when connecting to Qdrant Cloud.",
                    "Set QDRANT_API_KEY alongside QDRANT_URL in backend environment variables.",
                )
            self.client = QdrantClient(
                url=self.qdrant_url,
                api_key=api_key,
                timeout=int(max(5, timeout)),
            )
        else:
            path = Path(qdrant_path or settings.QDRANT_PATH)
            path.mkdir(parents=True, exist_ok=True)
            self.client = QdrantClient(path=str(path))

        self._bm25_dirty = True
        self._bm25_index: BM25Okapi | None = None
        # Store lightweight (point_id, chunk_id, language, category) tuples instead of full raw texts in RAM.
        self._bm25_meta: list[tuple[Any, str, str, str]] = []
        self._collection_ready = False

    @property
    def storage_mode(self) -> str:
        if self.is_remote:
            return "qdrant_cloud"
        return "local_qdrant"

    def close(self) -> None:
        self.client.close()

    def collection_exists(self) -> bool:
        collections = self.client.get_collections().collections
        return any(c.name == self.collection_name for c in collections)

    def get_vector_size(self) -> int | None:
        if not self.collection_exists():
            return None
        info = self.client.get_collection(self.collection_name)
        vectors_cfg = info.config.params.vectors
        size = getattr(vectors_cfg, "size", None)
        if size is None and isinstance(vectors_cfg, dict) and vectors_cfg:
            first_cfg = next(iter(vectors_cfg.values()))
            size = getattr(first_cfg, "size", None)
        return int(size) if size is not None else None

    def ensure_payload_indexes(self) -> None:
        """Ensure Qdrant Cloud payload indexes exist for filtering and document updates."""
        if not self.is_remote or not self.collection_exists():
            return
        for field_name in _REMOTE_KEYWORD_INDEX_FIELDS:
            self.client.create_payload_index(
                collection_name=self.collection_name,
                field_name=field_name,
                field_schema=qmodels.PayloadSchemaType.KEYWORD,
                wait=True,
            )

    def ensure_collection(self, vector_size: int) -> None:
        if self.collection_exists():
            existing_size = self.get_vector_size()
            if existing_size == vector_size:
                self.ensure_payload_indexes()
                return
            # Dimension mismatch (e.g. switched embedding dimensions): recreate cleanly.
            self.client.delete_collection(self.collection_name)
            self._collection_ready = False

        self.client.create_collection(
            collection_name=self.collection_name,
            vectors_config=qmodels.VectorParams(
                size=vector_size,
                distance=qmodels.Distance.COSINE,
            ),
        )
        self.ensure_payload_indexes()
        self._bm25_dirty = True
        self._collection_ready = False

    def count_chunks(self) -> int:
        if not self.collection_exists():
            return 0
        return int(self.client.count(collection_name=self.collection_name, exact=True).count)

    def scroll_points(
        self,
        *,
        limit: int = 512,
        with_payload: bool | list[str] = True,
        with_vectors: bool = False,
    ) -> Iterator[Any]:
        """Yield all points across Qdrant pages safely."""
        if not self.collection_exists():
            return
        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection_name,
                limit=limit,
                offset=offset,
                with_payload=with_payload,
                with_vectors=with_vectors,
            )
            for point in points:
                yield point
            if offset is None:
                break

    def get_indexed_doc_stats(self) -> tuple[dict[str, str], dict[str, int]]:
        """Return ({doc_id: content_sha256}, {doc_id: chunk_count}) in a single scroll pass."""
        doc_hashes: dict[str, str] = {}
        doc_counts: dict[str, int] = defaultdict(int)
        for point in self.scroll_points(
            limit=512,
            with_payload=["doc_id", "content_sha256"],
            with_vectors=False,
        ):
            payload = point.payload or {}
            doc_id = payload.get("doc_id")
            if not doc_id:
                continue
            doc_counts[doc_id] += 1
            sha = payload.get("content_sha256")
            if sha:
                doc_hashes[doc_id] = sha
        return doc_hashes, dict(doc_counts)

    def get_indexed_doc_hashes(self) -> dict[str, str]:
        """Return {doc_id: content_sha256} for all documents currently indexed."""
        hashes, _ = self.get_indexed_doc_stats()
        return hashes

    def delete_document_chunks(self, doc_id: str) -> None:
        if not self.collection_exists():
            return
        self.ensure_payload_indexes()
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
            wait=True,
        )
        self._bm25_dirty = True

    def upsert_raw_points(
        self,
        points: list[qmodels.PointStruct],
        *,
        vector_size: int,
        batch_size: int = 64,
    ) -> int:
        """Upsert pre-computed Qdrant points in batches (used by one-time Cloud migration)."""
        if not points:
            return 0
        self.ensure_collection(vector_size)
        for start in range(0, len(points), batch_size):
            self.client.upsert(
                collection_name=self.collection_name,
                points=points[start : start + batch_size],
                wait=True,
            )
        self._bm25_dirty = True
        self._collection_ready = True
        return len(points)

    def upsert_chunks(self, chunks: list[DocumentChunk], vectors: list[list[float]]) -> int:
        if not chunks:
            return 0
        if len(chunks) != len(vectors):
            raise ValueError("Chunks and vectors must have the same length.")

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
        return self.upsert_raw_points(points, vector_size=len(vectors[0]), batch_size=64)

    def _rebuild_bm25_if_needed(self) -> None:
        if not self._bm25_dirty:
            return
        self._bm25_meta = []
        corpus_tokens: list[list[str]] = []

        for point in self.scroll_points(
            limit=512,
            with_payload=["chunk_id", "title", "section", "text", "language", "category"],
            with_vectors=False,
        ):
            payload = point.payload or {}
            cid = payload.get("chunk_id")
            if not cid:
                continue
            searchable = f"{payload.get('title', '')} {payload.get('section', '')} {payload.get('text', '')}"
            tokens = tokenize_for_bm25(searchable)
            if tokens:
                self._bm25_meta.append(
                    (
                        point.id,
                        str(cid),
                        str(payload.get("language") or "en"),
                        str(payload.get("category") or "general"),
                    )
                )
                corpus_tokens.append(tokens)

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
        if not self._collection_ready:
            if not self.collection_exists() or self.count_chunks() == 0:
                return []
            self._collection_ready = True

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

        # Supplement with BM25 lexical scores; fetch missing full payloads on demand for top hits only.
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
                    missing_point_scores: dict[Any, float] = {}
                    for idx in top_indices:
                        raw = float(raw_scores[idx])
                        if raw <= 0.0:
                            continue
                        point_id, cid, lang, cat = self._bm25_meta[idx]
                        if language_filter and lang != language_filter:
                            continue
                        if category_filter and cat != category_filter:
                            continue
                        norm_bm25 = raw / max_bm25
                        if cid in candidates:
                            candidates[cid]["bm25_score"] = norm_bm25
                        else:
                            missing_point_scores[point_id] = norm_bm25

                    if missing_point_scores:
                        fetched_points = self.client.retrieve(
                            collection_name=self.collection_name,
                            ids=list(missing_point_scores.keys()),
                            with_payload=True,
                            with_vectors=False,
                        )
                        for pt in fetched_points:
                            payload = dict(pt.payload or {})
                            cid = payload.get("chunk_id")
                            if not cid:
                                continue
                            candidates[cid] = {
                                "payload": payload,
                                "dense_score": 0.0,
                                "bm25_score": missing_point_scores.get(pt.id, 0.0),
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
        timeout=cfg.QDRANT_TIMEOUT_SECONDS,
    )
