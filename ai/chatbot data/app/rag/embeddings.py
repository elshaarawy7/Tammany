from abc import ABC, abstractmethod
import asyncio
import os
import threading
from typing import Any, Sequence

from google import genai
from google.genai import errors as genai_errors, types as genai_types
import httpx
import numpy as np

from app.core.config import Settings, settings
from app.core.error_handler import ApiError


def _l2_normalize(vector: Sequence[float]) -> list[float]:
    arr = np.asarray(vector, dtype=np.float32)
    norm = float(np.linalg.norm(arr))
    if norm > 0.0:
        arr = arr / norm
    return arr.tolist()


class EmbeddingProvider(ABC):
    """Abstract interface for text embedding providers."""

    model_name: str

    @abstractmethod
    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of documents/chunks into normalized float vectors."""

    async def embed_query(self, query: str) -> list[float]:
        """Embed a single user query."""
        vectors = await self.embed_texts([query])
        return vectors[0]


class BgeM3OnnxEmbeddingProvider(EmbeddingProvider):
    """In-process 1024-d BAAI/bge-m3 ONNX embedder (requires no Ollama daemon)."""

    def __init__(
        self,
        *,
        repo_id: str = "Xenova/bge-m3",
        onnx_file: str = "onnx/model_int8.onnx",
        max_length: int = 512,
        session: Any | None = None,
        tokenizer: Any | None = None,
    ) -> None:
        self.repo_id = repo_id
        self.onnx_file = onnx_file
        self.max_length = max_length
        self.model_name = "BAAI/bge-m3"
        self._session = session
        self._tokenizer = tokenizer
        self._load_lock = threading.Lock()

    def _ensure_loaded(self) -> tuple[Any, Any]:
        if self._session is not None and self._tokenizer is not None:
            return self._session, self._tokenizer

        with self._load_lock:
            if self._session is not None and self._tokenizer is not None:
                return self._session, self._tokenizer
            try:
                os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
                import onnxruntime as ort
                from huggingface_hub import hf_hub_download
                from tokenizers import Tokenizer

                tok_path = hf_hub_download(self.repo_id, "tokenizer.json")
                model_path = hf_hub_download(self.repo_id, self.onnx_file)
                tokenizer = Tokenizer.from_file(tok_path)
                tokenizer.enable_truncation(max_length=self.max_length)
                tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
                session = ort.InferenceSession(model_path, providers=["CPUExecutionProvider"])
                self._tokenizer = tokenizer
                self._session = session
            except Exception as exc:  # noqa: BLE001
                raise ApiError(
                    503,
                    "EMBEDDING_UNAVAILABLE",
                    "Could not initialize local BGE-M3 ONNX embedding model.",
                    "Check internet access/model cache or configure EMBEDDING_PROVIDER=huggingface or ollama.",
                ) from exc
        return self._session, self._tokenizer

    def _embed_sync(self, texts: list[str]) -> list[list[float]]:
        session, tokenizer = self._ensure_loaded()
        vectors: list[list[float]] = []
        batch_size = 16
        for start in range(0, len(texts), batch_size):
            batch = texts[start : start + batch_size]
            encodings = tokenizer.encode_batch(batch)
            input_ids = np.array([enc.ids for enc in encodings], dtype=np.int64)
            attention_mask = np.array([enc.attention_mask for enc in encodings], dtype=np.int64)
            outputs = session.run(
                None,
                {"input_ids": input_ids, "attention_mask": attention_mask},
            )[0]
            cls_batch = outputs[:, 0, :]
            for row in cls_batch:
                vectors.append(_l2_normalize(row))
        return vectors

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return await asyncio.to_thread(self._embed_sync, texts)


class HuggingFaceEmbeddingProvider(EmbeddingProvider):
    """Remote BAAI/bge-m3 1024-d embeddings via Hugging Face Inference Router (0 MB local model RAM)."""

    def __init__(self, api_key: str, model: str = "BAAI/bge-m3", timeout: float = 45.0) -> None:
        self.api_key = (api_key or "").strip()
        self.model_name = model
        self.timeout = timeout

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self.api_key:
            raise ApiError(
                503,
                "EMBEDDING_CONFIG_ERROR",
                "HF_TOKEN is not configured for Hugging Face embeddings.",
                "Set HF_TOKEN in backend environment variables or use EMBEDDING_PROVIDER=bge_m3_onnx.",
            )

        url = f"https://router.huggingface.co/hf-inference/models/{self.model_name}/pipeline/feature-extraction"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {"inputs": texts, "options": {"wait_for_model": True}}

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise ApiError(
                503,
                "EMBEDDING_UNAVAILABLE",
                "Could not reach Hugging Face embedding inference service.",
                "Check network connectivity and HF_TOKEN.",
            ) from exc

        if response.status_code >= 400:
            raise ApiError(
                502,
                "EMBEDDING_ERROR",
                f"Hugging Face embedding endpoint returned status {response.status_code}.",
                "Verify HF_TOKEN and HF_EMBED_MODEL configuration.",
            )

        raw = response.json()
        if not isinstance(raw, list) or len(raw) != len(texts):
            raise ApiError(
                502,
                "EMBEDDING_INVALID_RESPONSE",
                "Unexpected response format from Hugging Face embedding endpoint.",
                "Check HF_EMBED_MODEL or try EMBEDDING_PROVIDER=bge_m3_onnx.",
            )

        vectors: list[list[float]] = []
        for item in raw:
            vec = item[0] if (isinstance(item, list) and item and isinstance(item[0], list)) else item
            vectors.append(_l2_normalize(vec))
        return vectors


class OllamaEmbeddingProvider(EmbeddingProvider):
    """Optional embeddings via local or remote Ollama `/api/embed` endpoint."""

    def __init__(self, base_url: str, model: str, timeout: float = 90.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model
        self.timeout = timeout

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        url = f"{self.base_url}/api/embed"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    url,
                    json={"model": self.model_name, "input": texts},
                )
        except httpx.HTTPError as exc:
            raise ApiError(
                503,
                "EMBEDDING_UNAVAILABLE",
                "Could not connect to the Ollama embedding service.",
                "Ensure Ollama is running or switch EMBEDDING_PROVIDER=bge_m3_onnx.",
            ) from exc

        if response.status_code >= 400:
            raise ApiError(
                503,
                "EMBEDDING_ERROR",
                f"Ollama embedding request failed ({response.status_code}).",
                f"Verify that model '{self.model_name}' is available in Ollama.",
            )

        data = response.json()
        embeddings = data.get("embeddings")
        if not isinstance(embeddings, list) or len(embeddings) != len(texts):
            raise ApiError(
                502,
                "EMBEDDING_INVALID_RESPONSE",
                "Unexpected embedding response from Ollama.",
                "Check Ollama logs and embedding model compatibility.",
            )
        return [_l2_normalize(vec) for vec in embeddings]


class OpenAICompatibleEmbeddingProvider(EmbeddingProvider):
    """Embeddings via OpenAI-compatible `/embeddings` endpoint."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 60.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = (api_key or "").strip()
        self.model_name = model
        self.timeout = timeout

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if not self.api_key:
            raise ApiError(
                503,
                "EMBEDDING_CONFIG_ERROR",
                "OPENAI_API_KEY is not configured for embeddings.",
                "Set OPENAI_API_KEY in backend environment variables or use EMBEDDING_PROVIDER=bge_m3_onnx.",
            )
        url = f"{self.base_url}/embeddings"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    url,
                    headers=headers,
                    json={"model": self.model_name, "input": texts},
                )
        except httpx.HTTPError as exc:
            raise ApiError(
                503,
                "EMBEDDING_UNAVAILABLE",
                "Could not connect to OpenAI-compatible embedding endpoint.",
                "Check network connectivity and OPENAI_BASE_URL.",
            ) from exc

        if response.status_code >= 400:
            raise ApiError(
                502,
                "EMBEDDING_ERROR",
                f"Embedding API returned status {response.status_code}.",
                "Verify API key and embedding model name.",
            )

        items = sorted(response.json().get("data", []), key=lambda item: item.get("index", 0))
        return [_l2_normalize(item["embedding"]) for item in items]


class GeminiEmbeddingProvider(EmbeddingProvider):
    """Google Gemini embeddings powered by the official `google-genai` SDK with rate-limit backoff."""

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-embedding-001",
        output_dimensionality: int | None = None,
        timeout: float = 60.0,
        client: Any | None = None,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model_name = model
        self.output_dimensionality = output_dimensionality
        self.timeout = timeout
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.api_key:
            raise ApiError(
                503,
                "EMBEDDING_CONFIG_ERROR",
                "GEMINI_API_KEY is not configured for Gemini embeddings.",
                "Set GEMINI_API_KEY in backend environment variables or use EMBEDDING_PROVIDER=bge_m3_onnx.",
            )
        timeout_ms = max(1000, int(self.timeout * 1000))
        self._client = genai.Client(
            api_key=self.api_key,
            http_options=genai_types.HttpOptions(timeout=timeout_ms),
        )
        return self._client

    async def _embed_batch_with_retry(
        self,
        client: Any,
        batch: list[str],
        config: genai_types.EmbedContentConfig,
        max_attempts: int = 6,
    ) -> Any:
        """Call Gemini SDK embed_content with exponential backoff on 429 rate-limits and 5xx errors."""
        last_exc: genai_errors.APIError | None = None
        for attempt in range(max_attempts):
            try:
                return await client.aio.models.embed_content(
                    model=self.model_name,
                    contents=batch,
                    config=config,
                )
            except genai_errors.APIError as exc:
                code = getattr(exc, "code", 502) or 502
                if code != 429 and code < 500:
                    raise
                last_exc = exc
                if attempt == max_attempts - 1:
                    break
                delay = min(2.0**attempt * 2.0, 60.0)
                await asyncio.sleep(delay)
        assert last_exc is not None
        raise last_exc

    async def _embed_with_task_type(self, texts: list[str], task_type: str) -> list[list[float]]:
        if not texts:
            return []
        client = self._get_client()
        config_kwargs: dict[str, Any] = {"task_type": task_type}
        if self.output_dimensionality is not None:
            config_kwargs["output_dimensionality"] = self.output_dimensionality
        config = genai_types.EmbedContentConfig(**config_kwargs)

        vectors: list[list[float]] = []
        batch_size = 32
        try:
            for start in range(0, len(texts), batch_size):
                batch = texts[start : start + batch_size]
                response = await self._embed_batch_with_retry(client, batch, config)
                embeddings = getattr(response, "embeddings", None) or []
                if len(embeddings) != len(batch):
                    raise ApiError(
                        502,
                        "EMBEDDING_INVALID_RESPONSE",
                        "Unexpected embedding count returned from Gemini SDK.",
                        "Check GEMINI_EMBED_MODEL configuration.",
                    )
                for emb in embeddings:
                    values = getattr(emb, "values", None) or []
                    if not values:
                        raise ApiError(
                            502,
                            "EMBEDDING_INVALID_RESPONSE",
                            "Gemini embedding API returned no vector values.",
                            "Verify GEMINI_EMBED_MODEL.",
                        )
                    vectors.append(_l2_normalize(values))
        except genai_errors.APIError as exc:
            code = getattr(exc, "code", 502) or 502
            raise ApiError(
                502,
                "EMBEDDING_ERROR",
                f"Gemini embedding API returned status {code}.",
                "Verify GEMINI_API_KEY and GEMINI_EMBED_MODEL.",
            ) from exc
        except (httpx.HTTPError, TimeoutError, OSError) as exc:
            raise ApiError(
                503,
                "EMBEDDING_UNAVAILABLE",
                "Could not connect to Gemini embedding endpoint.",
                "Check network connectivity and try again.",
            ) from exc
        return vectors

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        return await self._embed_with_task_type(texts, task_type="RETRIEVAL_DOCUMENT")

    async def embed_query(self, query: str) -> list[float]:
        vectors = await self._embed_with_task_type([query], task_type="RETRIEVAL_QUERY")
        return vectors[0]


def create_embedding_provider(
    cfg: Settings = settings,
    *,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> EmbeddingProvider:
    provider = (provider_override or cfg.EMBEDDING_PROVIDER).lower()
    if provider == "bge_m3_onnx":
        return BgeM3OnnxEmbeddingProvider(
            repo_id=model_override or cfg.BGE_M3_ONNX_REPO,
            onnx_file=cfg.BGE_M3_ONNX_FILE,
            max_length=cfg.BGE_M3_MAX_LENGTH,
        )
    if provider == "huggingface":
        return HuggingFaceEmbeddingProvider(
            api_key=cfg.HF_TOKEN or "",
            model=model_override or cfg.HF_EMBED_MODEL,
        )
    if provider == "ollama":
        return OllamaEmbeddingProvider(
            base_url=cfg.OLLAMA_BASE_URL,
            model=model_override or cfg.OLLAMA_EMBED_MODEL,
            timeout=cfg.OLLAMA_TIMEOUT_SECONDS,
        )
    if provider == "gemini":
        return GeminiEmbeddingProvider(
            api_key=cfg.GEMINI_API_KEY or "",
            model=model_override or cfg.GEMINI_EMBED_MODEL,
            output_dimensionality=cfg.GEMINI_EMBED_DIMENSIONALITY,
            timeout=cfg.GEMINI_TIMEOUT_SECONDS,
        )
    if provider == "openai_compatible":
        return OpenAICompatibleEmbeddingProvider(
            base_url=cfg.OPENAI_BASE_URL,
            api_key=cfg.OPENAI_API_KEY or "",
            model=model_override or cfg.OPENAI_EMBED_MODEL,
        )
    raise ValueError(f"Unsupported embedding provider: {provider}")
