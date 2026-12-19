from abc import ABC, abstractmethod
from dataclasses import dataclass
import time
from typing import Any, Literal

from google import genai
from google.genai import errors as genai_errors, types as genai_types
import httpx

from app.core.config import Settings, settings
from app.core.error_handler import ApiError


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


class GeminiLLMProvider(LLMProvider):
    """Google Gemini chat completion provider powered by the official `google-genai` SDK."""

    provider_name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        thinking_budget: int | None = None,
        client: Any | None = None,
    ) -> None:
        self.api_key = (api_key or "").strip()
        self.model_name = model
        self.timeout = timeout
        self.thinking_budget = thinking_budget
        self._client = client

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.api_key:
            raise ApiError(
                503,
                "AI_CONFIG_ERROR",
                "GEMINI_API_KEY is not configured.",
                "Set GEMINI_API_KEY in backend environment variables or switch AI_PROVIDER=ollama.",
            )
        timeout_ms = max(1000, int(self.timeout * 1000))
        self._client = genai.Client(
            api_key=self.api_key,
            http_options=genai_types.HttpOptions(timeout=timeout_ms),
        )
        return self._client

    def _build_sdk_inputs(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float,
        max_tokens: int,
    ) -> tuple[list[genai_types.Content], genai_types.GenerateContentConfig]:
        system_parts = [m.content for m in messages if m.role == "system" and m.content.strip()]
        contents = [
            genai_types.Content(
                role="model" if m.role == "assistant" else "user",
                parts=[genai_types.Part.from_text(text=m.content)],
            )
            for m in messages
            if m.role != "system"
        ]
        # Default thinking_budget=0 for 2.5-flash when unset to avoid cut-off thinking-token replies.
        effective_budget = self.thinking_budget
        if effective_budget is None and "2.5-flash" in self.model_name.lower():
            effective_budget = 0

        config_kwargs: dict[str, Any] = {
            "system_instruction": "\n\n".join(system_parts) if system_parts else None,
            "temperature": temperature,
            "max_output_tokens": max(max_tokens, 2048),
        }
        if effective_budget is not None:
            config_kwargs["thinking_config"] = genai_types.ThinkingConfig(
                thinking_budget=effective_budget
            )
        return contents, genai_types.GenerateContentConfig(**config_kwargs)

    @staticmethod
    def _extract_response_text(response: Any) -> str:
        candidates = getattr(response, "candidates", None) or []
        parts_text: list[str] = []
        if candidates:
            content_obj = getattr(candidates[0], "content", None)
            parts = getattr(content_obj, "parts", None) or []
            for part in parts:
                if getattr(part, "thought", False):
                    continue
                text_val = getattr(part, "text", None)
                if text_val:
                    parts_text.append(text_val)
        if parts_text:
            return "".join(parts_text).strip()
        try:
            fallback_text = getattr(response, "text", None) or ""
            return fallback_text.strip()
        except ValueError:
            return ""

    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 2048,
    ) -> LLMResult:
        started = time.perf_counter()
        client = self._get_client()
        contents, config = self._build_sdk_inputs(
            messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        response = None
        last_exc: Exception | None = None
        for _ in range(2):
            try:
                response = await client.aio.models.generate_content(
                    model=self.model_name,
                    contents=contents,
                    config=config,
                )
                break
            except genai_errors.APIError as exc:
                code = getattr(exc, "code", 502) or 502
                if code == 429:
                    raise ApiError(
                        429,
                        "AI_RATE_LIMITED",
                        "Gemini API rate limit or quota exceeded.",
                        "Wait briefly and try again, or inspect your Gemini API quota.",
                    ) from exc
                if code in (401, 403):
                    raise ApiError(
                        503,
                        "AI_AUTH_ERROR",
                        "Gemini API key was rejected or lacks permission.",
                        "Verify GEMINI_API_KEY in backend environment variables.",
                    ) from exc
                raise ApiError(
                    502,
                    "AI_MODEL_ERROR",
                    f"Gemini API returned status {code}.",
                    "Verify GEMINI_API_KEY and GEMINI_CHAT_MODEL configuration.",
                ) from exc
            except (httpx.HTTPError, TimeoutError, OSError) as exc:
                last_exc = exc
            except ApiError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise ApiError(
                    502,
                    "AI_MODEL_ERROR",
                    "Unexpected error from Gemini AI service.",
                    "Try again in a moment or inspect backend logs.",
                ) from exc

        if response is None:
            raise ApiError(
                503,
                "AI_SERVICE_UNAVAILABLE",
                "Could not connect to Google Gemini API.",
                "Check network connectivity and try again.",
            ) from last_exc

        content = self._extract_response_text(response)
        if not content:
            raise ApiError(
                502,
                "AI_EMPTY_RESPONSE",
                "Gemini returned an empty or filtered response.",
                "Try rephrasing your question in clear educational medical terms.",
            )

        usage = getattr(response, "usage_metadata", None)
        latency_ms = int((time.perf_counter() - started) * 1000)
        return LLMResult(
            text=content,
            model=self.model_name,
            provider=self.provider_name,
            latency_ms=latency_ms,
            prompt_tokens=getattr(usage, "prompt_token_count", None),
            completion_tokens=getattr(usage, "candidates_token_count", None),
        )


class OllamaLLMProvider(LLMProvider):
    """Optional local or remote Ollama `/api/chat` fallback client."""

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
                "Ensure Ollama is running or switch AI_PROVIDER=gemini.",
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
        self.base_url = base_url.rstrip("/")
        self.api_key = (api_key or "").strip()
        self.model_name = model
        self.timeout = timeout

    async def generate(
        self,
        messages: list[ChatTurn],
        *,
        temperature: float = 0.15,
        max_tokens: int = 850,
    ) -> LLMResult:
        if not self.api_key:
            raise ApiError(
                503,
                "AI_CONFIG_ERROR",
                "OPENAI_API_KEY is not configured.",
                "Set OPENAI_API_KEY in backend environment variables or use AI_PROVIDER=gemini.",
            )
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


def create_llm_provider(
    cfg: Settings = settings,
    *,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> LLMProvider:
    provider = (provider_override or cfg.AI_PROVIDER).lower()
    if provider == "gemini":
        return GeminiLLMProvider(
            api_key=cfg.GEMINI_API_KEY or "",
            model=model_override or cfg.GEMINI_CHAT_MODEL,
            timeout=cfg.GEMINI_TIMEOUT_SECONDS,
            thinking_budget=cfg.GEMINI_THINKING_BUDGET,
        )
    if provider == "ollama":
        return OllamaLLMProvider(
            base_url=cfg.OLLAMA_BASE_URL,
            model=model_override or cfg.OLLAMA_CHAT_MODEL,
            timeout=cfg.OLLAMA_TIMEOUT_SECONDS,
        )
    if provider == "openai_compatible":
        return OpenAICompatibleLLMProvider(
            base_url=cfg.OPENAI_BASE_URL,
            api_key=cfg.OPENAI_API_KEY or "",
            model=model_override or cfg.OPENAI_CHAT_MODEL,
        )
    raise ValueError(f"Unsupported AI provider: {provider}")
