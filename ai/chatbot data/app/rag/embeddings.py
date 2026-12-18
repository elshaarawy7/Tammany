from abc import ABC, abstractmethod
import asyncio
from typing import Sequence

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


class OllamaEmbeddingProvider(EmbeddingProvider):
    """Embeddings via local or remote Ollama `/api/embed` endpoint."""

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
                "Ensure Ollama is running and the embedding model is pulled.",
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
        if not api_key:
            raise ApiError(
                503,
                "EMBEDDING_CONFIG_ERROR",
                "OPENAI_API_KEY is not configured for embeddings.",
                "Set OPENAI_API_KEY in .env or switch EMBEDDING_PROVIDER=ollama.",
            )
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model_name = model
        self.timeout = timeout

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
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
    """Embeddings via Google Gemini Generative Language API."""

    def __init__(self, api_key: str, model: str, timeout: float = 60.0) -> None:
        if not api_key:
            raise ApiError(
                503,
                "EMBEDDING_CONFIG_ERROR",
                "GEMINI_API_KEY is not configured for embeddings.",
                "Set GEMINI_API_KEY in .env or switch EMBEDDING_PROVIDER=ollama.",
            )
        self.api_key = api_key
        self.model_name = model
        self.timeout = timeout

    async def embed_texts(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        vectors: list[list[float]] = []
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:embedContent"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                for text in texts:
                    response = await self._post_with_retry(client, url, text)
                    if response.status_code >= 400:
                        raise ApiError(
                            502,
                            "EMBEDDING_ERROR",
                            f"Gemini embedding API returned status {response.status_code}.",
                            "Verify GEMINI_API_KEY and GEMINI_EMBED_MODEL.",
                        )
                    values = self._extract_values(response.json())
                    if not values:
                        raise ApiError(
                            502,
                            "EMBEDDING_INVALID_RESPONSE",
                            "Gemini embedding API returned no vector values.",
                            "Verify GEMINI_EMBED_MODEL.",
                        )
                    vectors.append(_l2_normalize(values))
        except httpx.HTTPError as exc:
            raise ApiError(
                503,
                "EMBEDDING_UNAVAILABLE",
                "Could not connect to Gemini embedding endpoint.",
                "Check network connectivity and try again.",
            ) from exc
        return vectors

    async def _post_with_retry(
        self, client: httpx.AsyncClient, url: str, text: str, max_attempts: int = 6
    ) -> httpx.Response:
        """POST one embedContent request, backing off on rate limits (429) and 5xx errors."""
        response: httpx.Response | None = None
        for attempt in range(max_attempts):
            response = await client.post(
                url,
                params={"key": self.api_key},
                json={"content": {"parts": [{"text": text}]}},
            )
            if response.status_code != 429 and response.status_code < 500:
                return response
            if attempt == max_attempts - 1:
                break
            retry_after = response.headers.get("retry-after", "")
            delay = float(retry_after) if retry_after.replace(".", "", 1).isdigit() else 2.0 ** attempt * 2
            await asyncio.sleep(min(delay, 60.0))
        assert response is not None
        return response

    @staticmethod
    def _extract_values(data: dict) -> list[float]:
        """Accept both response shapes: {"embedding": {"values": [...]}} and {"embeddings": [{"values": [...]}]}."""
        single = data.get("embedding")
        if isinstance(single, dict) and single.get("values"):
            return single["values"]
        many = data.get("embeddings")
        if isinstance(many, list) and many and isinstance(many[0], dict):
            return many[0].get("values") or []
        return []


def create_embedding_provider(
    cfg: Settings = settings,
    *,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> EmbeddingProvider:
    provider = (provider_override or cfg.EMBEDDING_PROVIDER).lower()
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
        )
    if provider == "openai_compatible":
        return OpenAICompatibleEmbeddingProvider(
            base_url=cfg.OPENAI_BASE_URL,
            api_key=cfg.OPENAI_API_KEY or "",
            model=model_override or cfg.OPENAI_EMBED_MODEL,
        )
    raise ValueError(f"Unsupported embedding provider: {provider}")
