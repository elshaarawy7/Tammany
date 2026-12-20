from abc import ABC, abstractmethod
from dataclasses import dataclass
import logging
import re
import time
from typing import Literal

import httpx

from app.core.config import Settings, settings
from app.core.error_handler import ApiError

logger = logging.getLogger(__name__)


def _gemini_error_detail(response: httpx.Response, api_key: str) -> str | None:
    try:
        body = response.json()
    except ValueError:
        return None
    if not isinstance(body, dict):
        return None
    error = body.get("error")
    message = error.get("message") if isinstance(error, dict) else None
    if not isinstance(message, str):
        return None

    if api_key:
        message = message.replace(api_key, "[REDACTED]")
    message = re.sub(r"(?i)([?&]key=)[^&\s]+", r"\1[REDACTED]", message)
    message = " ".join(message.split())[:500]
    return message or None


@dataclass(frozen=True)
class ChatTurn:
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    provider: str
    latency_ms: int
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class LLMProvider(ABC):
    """Abstract interface for chat completion LLM providers."""

    provider_name: str
    model_name: str

    @abstractmethod
    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 850,
    ) -> LLMResult:
        """Generate a completion given system + history + user turns."""


class OllamaLLMProvider(LLMProvider):
    """Local or remote Ollama `/api/chat` client."""

    provider_name = "ollama"

    def __init__(self, base_url: str, model: str, timeout: float = 90.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.model_name = model
        self.timeout = timeout

    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 850,
    ) -> LLMResult:
        started = time.perf_counter()
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model_name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, json=payload)
        except httpx.HTTPError as exc:
            raise ApiError(
                503,
                "AI_SERVICE_UNAVAILABLE",
                "Could not reach the Ollama AI service.",
                "Ensure Ollama is running locally and try again.",
            ) from exc

        if response.status_code >= 400:
            raise ApiError(
                503,
                "AI_MODEL_ERROR",
                f"Ollama returned status {response.status_code} for model '{self.model_name}'.",
                f"Verify that model '{self.model_name}' is pulled in Ollama.",
            )

        data = response.json()
        content = (data.get("message") or {}).get("content", "").strip()
        if not content:
            raise ApiError(
                502,
                "AI_EMPTY_RESPONSE",
                "The AI model returned an empty response.",
                "Try rephrasing your question or switching models.",
            )

        latency_ms = int((time.perf_counter() - started) * 1000)
        return LLMResult(
            text=content,
            model=self.model_name,
            provider=self.provider_name,
            latency_ms=latency_ms,
            prompt_tokens=data.get("prompt_eval_count"),
            completion_tokens=data.get("eval_count"),
        )


class OpenAICompatibleLLMProvider(LLMProvider):
    """OpenAI / Groq / OpenRouter compatible `/chat/completions` client."""

    provider_name = "openai_compatible"

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 60.0) -> None:
        if not api_key:
            raise ApiError(
                503,
                "AI_CONFIG_ERROR",
                "OPENAI_API_KEY is not configured.",
                "Set OPENAI_API_KEY in .env or switch AI_PROVIDER=ollama.",
            )
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model_name = model
        self.timeout = timeout

    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 850,
    ) -> LLMResult:
        started = time.perf_counter()
        url = f"{self.base_url}/chat/completions"
        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model_name,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.HTTPError as exc:
            raise ApiError(
                503,
                "AI_SERVICE_UNAVAILABLE",
                "Could not connect to OpenAI-compatible chat endpoint.",
                "Check network connectivity and try again.",
            ) from exc

        if response.status_code >= 400:
            raise ApiError(
                502,
                "AI_MODEL_ERROR",
                f"Chat API returned status {response.status_code}.",
                "Check API key, quota, and configured model name.",
            )

        data = response.json()
        choices = data.get("choices") or []
        content = (choices[0].get("message", {}).get("content", "") if choices else "").strip()
        if not content:
            raise ApiError(
                502,
                "AI_EMPTY_RESPONSE",
                "The AI provider returned an empty response.",
                "Try again in a moment.",
            )
        usage = data.get("usage") or {}
        latency_ms = int((time.perf_counter() - started) * 1000)
        return LLMResult(
            text=content,
            model=self.model_name,
            provider=self.provider_name,
            latency_ms=latency_ms,
            prompt_tokens=usage.get("prompt_tokens"),
            completion_tokens=usage.get("completion_tokens"),
        )


class GeminiLLMProvider(LLMProvider):
    """Google Gemini `generateContent` REST client."""

    provider_name = "gemini"

    def __init__(self, api_key: str, model: str, timeout: float = 60.0) -> None:
        if not api_key:
            raise ApiError(
                503,
                "AI_CONFIG_ERROR",
                "GEMINI_API_KEY is not configured.",
                "Set GEMINI_API_KEY in .env or switch AI_PROVIDER=ollama.",
            )
        self.api_key = api_key
        self.model_name = model
        self.timeout = timeout

    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 2048,
    ) -> LLMResult:
        started = time.perf_counter()
        system_parts = [m.content for m in messages if m.role == "system"]
        contents = [
            {
                "role": "model" if m.role == "assistant" else "user",
                "parts": [{"text": m.content}],
            }
            for m in messages
            if m.role != "system"
        ]
        payload: dict = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max(max_tokens, 2048),
                "thinkingConfig": {"thinkingBudget": 0},
            },
        }
        if system_parts:
            payload["system_instruction"] = {"parts": [{"text": "\n\n".join(system_parts)}]}

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent"
        response = None
        last_exc: Exception | None = None
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for _ in range(2):
                try:
                    response = await client.post(url, params={"key": self.api_key}, json=payload)
                    break
                except httpx.HTTPError as exc:
                    last_exc = exc

        if response is None:
            raise ApiError(
                503,
                "AI_SERVICE_UNAVAILABLE",
                "Could not connect to Gemini API.",
                "Check network connectivity and try again.",
            ) from last_exc

        if response.status_code >= 400:
            error_detail = _gemini_error_detail(response, self.api_key)
            logger.warning(
                "Gemini API request failed status=%d error=%s",
                response.status_code,
                error_detail or "no error message returned",
            )
            message = f"Gemini API returned status {response.status_code}."
            if error_detail:
                message = f"{message} {error_detail}"
            raise ApiError(
                502,
                "AI_MODEL_ERROR",
                message,
                "Verify GEMINI_API_KEY and GEMINI_CHAT_MODEL.",
            )

        data = response.json()
        candidates = data.get("candidates") or []
        parts = (candidates[0].get("content", {}).get("parts") if candidates else []) or []
        content = "".join(
            p.get("text", "") for p in parts if not p.get("thought")
        ).strip()
        if not content:
            raise ApiError(
                502,
                "AI_EMPTY_RESPONSE",
                "Gemini returned an empty response.",
                "Try rephrasing your question.",
            )
        usage = data.get("usageMetadata") or {}
        latency_ms = int((time.perf_counter() - started) * 1000)
        return LLMResult(
            text=content,
            model=self.model_name,
            provider=self.provider_name,
            latency_ms=latency_ms,
            prompt_tokens=usage.get("promptTokenCount"),
            completion_tokens=usage.get("candidatesTokenCount"),
        )


def create_llm_provider(
    cfg: Settings = settings,
    *,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> LLMProvider:
    provider = (provider_override or cfg.AI_PROVIDER).lower()
    if provider == "ollama":
        return OllamaLLMProvider(
            base_url=cfg.OLLAMA_BASE_URL,
            model=model_override or cfg.OLLAMA_CHAT_MODEL,
            timeout=cfg.OLLAMA_TIMEOUT_SECONDS,
        )
    if provider == "gemini":
        return GeminiLLMProvider(
            api_key=cfg.GEMINI_API_KEY or "",
            model=model_override or cfg.GEMINI_CHAT_MODEL,
        )
    if provider == "openai_compatible":
        return OpenAICompatibleLLMProvider(
            base_url=cfg.OPENAI_BASE_URL,
            api_key=cfg.OPENAI_API_KEY or "",
            model=model_override or cfg.OPENAI_CHAT_MODEL,
        )
    raise ValueError(f"Unsupported AI provider: {provider}")
