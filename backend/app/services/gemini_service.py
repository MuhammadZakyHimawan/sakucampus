from __future__ import annotations

import json
from dataclasses import dataclass
from urllib.parse import quote

import httpx

from app.config import get_settings
from app.core.categories import is_valid_category

GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"


class GeminiServiceError(Exception):
    def __init__(self, message: str, error_type: str) -> None:
        super().__init__(message)
        self.error_type = error_type


@dataclass(frozen=True, slots=True)
class GeminiResult:
    text: str
    model: str
    tokens_in: int
    tokens_out: int


@dataclass(frozen=True, slots=True)
class GeminiClassification:
    type: str
    category: str
    confidence: float
    model: str
    tokens_in: int
    tokens_out: int


def _extract_text(payload: dict[str, object]) -> str:
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise GeminiServiceError("Gemini tidak mengembalikan hasil.", "invalid_response")

    first = candidates[0]
    if not isinstance(first, dict):
        raise GeminiServiceError("Respons Gemini tidak valid.", "invalid_response")

    content = first.get("content")
    if not isinstance(content, dict):
        raise GeminiServiceError("Respons Gemini tidak valid.", "invalid_response")

    parts = content.get("parts")
    if not isinstance(parts, list):
        raise GeminiServiceError("Respons Gemini tidak valid.", "invalid_response")

    texts: list[str] = []
    for part in parts:
        if isinstance(part, dict) and isinstance(part.get("text"), str):
            texts.append(part["text"])
    if not texts:
        raise GeminiServiceError("Gemini tidak mengembalikan teks.", "invalid_response")
    return "".join(texts).strip()


def _extract_usage(payload: dict[str, object]) -> tuple[int, int]:
    usage = payload.get("usageMetadata")
    if not isinstance(usage, dict):
        return 0, 0
    tokens_in = usage.get("promptTokenCount")
    tokens_out = usage.get("candidatesTokenCount")
    return (
        tokens_in if isinstance(tokens_in, int) else 0,
        tokens_out if isinstance(tokens_out, int) else 0,
    )


def generate_content(prompt: str, *, model: str | None = None) -> GeminiResult:
    settings = get_settings()
    if not settings.gemini_api_key:
        raise GeminiServiceError(
            "GEMINI_API_KEY belum dikonfigurasi pada backend.",
            "missing_api_key",
        )

    selected_model = (model or settings.gemini_model).strip()
    url = f"{GEMINI_API_BASE_URL}/models/{quote(selected_model, safe='')}:generateContent"

    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.post(
                url,
                params={"key": settings.gemini_api_key},
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
            response.raise_for_status()
            payload = response.json()
    except httpx.TimeoutException as exc:
        raise GeminiServiceError("Permintaan Gemini mengalami timeout.", "timeout") from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status == 429:
            raise GeminiServiceError(
                "Kuota API Gemini habis atau terlalu banyak permintaan.",
                "quota_exceeded",
            ) from exc
        if status in {401, 403}:
            raise GeminiServiceError(
                "Kunci API Gemini tidak valid atau tidak memiliki akses.",
                "authentication_failed",
            ) from exc
        if status >= 500:
            raise GeminiServiceError(
                "Layanan Gemini sedang tidak tersedia.",
                "gemini_server_error",
            ) from exc
        raise GeminiServiceError(
            f"Gemini menolak permintaan dengan status {status}.",
            "gemini_http_error",
        ) from exc
    except httpx.RequestError as exc:
        raise GeminiServiceError(
            "Tidak dapat terhubung ke layanan Gemini.",
            "network_error",
        ) from exc
    except ValueError as exc:
        raise GeminiServiceError("Respons Gemini bukan JSON valid.", "invalid_response") from exc

    if not isinstance(payload, dict):
        raise GeminiServiceError("Respons Gemini tidak valid.", "invalid_response")

    tokens_in, tokens_out = _extract_usage(payload)
    return GeminiResult(
        text=_extract_text(payload),
        model=selected_model,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
    )


def _strip_code_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```") and stripped.endswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 2:
            return "\n".join(lines[1:-1]).strip()
    return stripped


def classify_transaction_text(raw_text: str) -> GeminiClassification:
    prompt = (
        "Klasifikasi transaksi keuangan mahasiswa. "
        "Balas HANYA JSON dengan kunci type, category, confidence. "
        "type harus salah satu dari income, expense, transfer. "
        "Untuk expense category harus salah satu dari: Kebutuhan Primer, Gaya Hidup, "
        "Pendidikan, Transportasi, Kesehatan, Tagihan, Lainnya. "
        "Untuk income category harus salah satu dari: Uang Saku, Beasiswa, "
        "Gaji/Part-time, Hadiah, Lainnya. Untuk transfer category harus Lainnya. "
        "confidence adalah angka 0 sampai 1. Jangan sertakan penjelasan lain.\n"
        f'Teks transaksi: """{raw_text}"""'
    )
    result = generate_content(prompt)

    try:
        payload = json.loads(_strip_code_fence(result.text))
    except json.JSONDecodeError as exc:
        raise GeminiServiceError(
            "Gemini tidak mengembalikan JSON yang valid.",
            "invalid_response",
        ) from exc

    if not isinstance(payload, dict):
        raise GeminiServiceError("Respons Gemini tidak valid.", "invalid_response")

    tx_type = str(payload.get("type", "")).strip().lower()
    category = str(payload.get("category", "")).strip()
    try:
        confidence = float(payload.get("confidence", 0.0))
    except (TypeError, ValueError) as exc:
        raise GeminiServiceError(
            "Nilai confidence Gemini tidak valid.",
            "invalid_response",
        ) from exc

    if not is_valid_category(tx_type, category):
        raise GeminiServiceError(
            "Kategori dari Gemini tidak dikenal.",
            "invalid_response",
        )
    if not 0.0 <= confidence <= 1.0:
        confidence = 0.7

    return GeminiClassification(
        type=tx_type,
        category=category,
        confidence=round(confidence, 4),
        model=result.model,
        tokens_in=result.tokens_in,
        tokens_out=result.tokens_out,
    )
