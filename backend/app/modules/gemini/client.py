from __future__ import annotations

import asyncio
import logging
from typing import Any, Protocol

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)

_MAX_ATTEMPTS = 3
_NON_BLOCKING_FINISH_REASONS = frozenset({"STOP", "FINISH_REASON_UNSPECIFIED"})


class GeminiClientProtocol(Protocol):
    @property
    def model_name(self) -> str: ...

    async def generate_text(
        self,
        *,
        system_prompt: str,
        prompt: str,
        json_mode: bool = False,
        max_output_tokens: int = 512,
    ) -> str | None: ...


class GeminiHttpError(Exception):
    pass


class GeminiHttpClient:
    """Minimal Gemini generateContent client using the existing httpx dependency."""

    def __init__(
        self,
        api_key: str,
        *,
        model: str,
        timeout_seconds: int,
        base_url: str = "https://generativelanguage.googleapis.com/v1beta/models",
        _transport: httpx.AsyncBaseTransport | None = None,
        _backoff_seconds: float = 0.25,
        _max_attempts: int = _MAX_ATTEMPTS,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._timeout = httpx.Timeout(timeout_seconds, connect=min(5.0, timeout_seconds))
        self._endpoint = f"{base_url.rstrip('/')}/{model}:generateContent"
        self._transport = _transport
        self._backoff_seconds = max(0.0, _backoff_seconds)
        self._max_attempts = max(1, _max_attempts)

    @property
    def model_name(self) -> str:
        return self._model

    def _is_gemini_3_model(self) -> bool:
        name = self._model.strip().lower()
        if name.startswith("models/"):
            name = name[len("models/") :]
        return name.startswith("gemini-3")

    def _extract_text(self, data: Any) -> str | None:
        if not isinstance(data, dict):
            return None
        blocking_reason: str | None = None
        candidates = data.get("candidates", [])
        if not isinstance(candidates, list):
            return None
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            finish_reason = candidate.get("finishReason")
            content = candidate.get("content")
            if isinstance(content, dict):
                parts = content.get("parts", [])
                if isinstance(parts, list):
                    text = "".join(
                        part.get("text", "")
                        for part in parts
                        if isinstance(part, dict) and isinstance(part.get("text"), str)
                    ).strip()
                    if text:
                        return text
            if finish_reason and finish_reason not in _NON_BLOCKING_FINISH_REASONS:
                blocking_reason = str(finish_reason)
        if blocking_reason is not None:
            logger.warning(
                "Gemini returned no usable text for model %s (finishReason=%s)",
                self._model,
                blocking_reason,
            )
        else:
            logger.warning("Gemini returned no usable text for model %s", self._model)
        return None

    async def _sleep_before_retry(self, attempt: int) -> None:
        if self._backoff_seconds > 0:
            await asyncio.sleep(self._backoff_seconds * (2**attempt))

    async def generate_text(
        self,
        *,
        system_prompt: str,
        prompt: str,
        json_mode: bool = False,
        max_output_tokens: int = 512,
    ) -> str | None:
        generation_config: dict[str, Any] = {
            "temperature": 0 if json_mode else 0.2,
            "maxOutputTokens": max_output_tokens,
        }
        if self._is_gemini_3_model():
            generation_config["thinkingLevel"] = "MINIMAL"
        if json_mode:
            generation_config["responseMimeType"] = "application/json"

        payload: dict[str, Any] = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generation_config,
        }
        headers = {"Content-Type": "application/json", "x-goog-api-key": self._api_key}

        async with httpx.AsyncClient(timeout=self._timeout, transport=self._transport) as client:
            for attempt in range(self._max_attempts):
                try:
                    response = await client.post(self._endpoint, headers=headers, json=payload)
                    response.raise_for_status()
                    return self._extract_text(response.json())
                except httpx.HTTPStatusError as exc:
                    status = exc.response.status_code
                    retryable = status == 429 or 500 <= status < 600
                    logger.warning(
                        "Gemini request failed for model %s (status=%s, attempt=%s/%s)",
                        self._model,
                        status,
                        attempt + 1,
                        self._max_attempts,
                    )
                    if retryable and attempt + 1 < self._max_attempts:
                        await self._sleep_before_retry(attempt)
                        continue
                    return None
                except httpx.TransportError as exc:
                    logger.warning(
                        "Gemini transport error for model %s (%s, attempt=%s/%s)",
                        self._model,
                        type(exc).__name__,
                        attempt + 1,
                        self._max_attempts,
                    )
                    if attempt + 1 < self._max_attempts:
                        await self._sleep_before_retry(attempt)
                        continue
                    return None
                except httpx.HTTPError as exc:
                    logger.warning(
                        "Gemini request error for model %s (%s)",
                        self._model,
                        type(exc).__name__,
                    )
                    return None
                except (ValueError, TypeError, KeyError) as exc:
                    logger.warning(
                        "Gemini response error for model %s (%s)",
                        self._model,
                        type(exc).__name__,
                    )
                    return None
        return None


class DisabledGeminiClient:
    """Used when no API key is configured; never attempts a network call."""

    def __init__(self, model: str) -> None:
        self._model = model

    @property
    def model_name(self) -> str:
        return self._model

    async def generate_text(
        self,
        *,
        system_prompt: str,
        prompt: str,
        json_mode: bool = False,
        max_output_tokens: int = 512,
    ) -> str | None:
        return None


_gemini_client_override: GeminiClientProtocol | None = None


def set_gemini_client_override(client: GeminiClientProtocol | None) -> None:
    global _gemini_client_override
    _gemini_client_override = client


def get_gemini_client() -> GeminiClientProtocol:
    if _gemini_client_override is not None:
        return _gemini_client_override
    settings = get_settings()
    if not settings.gemini_enabled or not settings.gemini_api_key:
        return DisabledGeminiClient(model=settings.gemini_model)
    return GeminiHttpClient(
        settings.gemini_api_key,
        model=settings.gemini_model,
        timeout_seconds=settings.gemini_timeout_seconds,
    )
