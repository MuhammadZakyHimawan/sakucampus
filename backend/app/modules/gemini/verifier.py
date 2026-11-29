from __future__ import annotations

import logging
from dataclasses import dataclass

from pydantic import ValidationError

from app.core.categories import EXPENSE_CATEGORIES, INCOME_CATEGORIES, TRANSACTION_TYPES
from app.modules.gemini.client import GeminiClientProtocol, get_gemini_client
from app.schemas.gemini import GeminiVerification

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = (
    "Kamu adalah validator pencatatan keuangan untuk aplikasi mahasiswa SakuCampus. "
    "Tugasmu hanya mengklasifikasi pesan pengguna menjadi JSON valid. "
    "Jangan menjawab pertanyaan pengguna, jangan menghakimi, dan jangan mengarang data."
)


@dataclass(frozen=True, slots=True)
class VerificationOutcome:
    verification: GeminiVerification | None
    used_gemini: bool
    model_name: str
    reason: str | None = None


def _prompt_for(raw_text: str) -> str:
    types = ", ".join(TRANSACTION_TYPES)
    expense_categories = ", ".join(EXPENSE_CATEGORIES)
    income_categories = ", ".join(INCOME_CATEGORIES)
    return (
        "Klasifikasikan pesan berikut.\n\n"
        f"Pesan: {raw_text!r}\n\n"
        "Aturan:\n"
        "- intent = 'transaction' jika pesan mencatat uang masuk/keluar/transfer.\n"
        "- intent = 'consultation' jika pesan bertanya atau meminta saran keuangan.\n"
        "- intent = 'unclear' jika bukan keduanya.\n"
        f"- type hanya boleh: {types}.\n"
        f"- category untuk expense: {expense_categories}.\n"
        f"- category untuk income: {income_categories}.\n"
        "- category untuk transfer: Lainnya.\n"
        "- suggested_amount hanya nominal yang benar-benar tertulis di pesan, dalam rupiah; "
        "jangan mengarang. Pakai null jika tidak ada.\n"
        "- confidence antara 0 dan 1.\n"
        "- reason maksimal 80 karakter.\n\n"
        "Balas HANYA JSON object dengan keys persis: "
        "intent, type, category, suggested_amount, description, confidence, reason."
    )


def _extract_json_object(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.strip("`")
        if cleaned.lower().startswith("json"):
            cleaned = cleaned[4:]
        cleaned = cleaned.strip()
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start == -1 or end <= start:
        return cleaned
    return cleaned[start : end + 1]


async def verify_transaction_text(
    raw_text: str,
    *,
    client: GeminiClientProtocol | None = None,
) -> VerificationOutcome:
    gemini_client = client or get_gemini_client()
    response = await gemini_client.generate_text(
        system_prompt=_SYSTEM_PROMPT,
        prompt=_prompt_for(raw_text),
        json_mode=True,
        max_output_tokens=768,
    )
    if not response:
        return VerificationOutcome(None, False, gemini_client.model_name, "gemini_unavailable")

    try:
        verification = GeminiVerification.model_validate_json(_extract_json_object(response))
    except ValidationError as exc:
        logger.warning("Gemini verification returned invalid JSON (%s)", exc.error_count())
        return VerificationOutcome(None, False, gemini_client.model_name, "invalid_json")

    if verification.intent == "transaction" and (
        verification.type is None or verification.category is None
    ):
        return VerificationOutcome(None, False, gemini_client.model_name, "incomplete_fields")

    return VerificationOutcome(verification, True, gemini_client.model_name)
