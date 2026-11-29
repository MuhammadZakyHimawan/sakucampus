from __future__ import annotations

from collections.abc import Sequence
from typing import TYPE_CHECKING

from sqlalchemy.orm import Session

from app.modules.gemini.client import GeminiClientProtocol, get_gemini_client
from app.modules.rule_engine.metrics import format_rupiah
from app.modules.rule_engine.service import RuleEvaluationResult, evaluate_user_finances
from app.schemas.consultant import ConsultantChatResponse, ConsultantTurn

if TYPE_CHECKING:
    from app.models import User

_SYSTEM_PROMPT = (
    "Kamu adalah konsultan keuangan mahasiswa SakuCampus. Jawab dalam bahasa Indonesia "
    "yang empatik, ringkas, dan tidak menghakimi. Gunakan HANYA angka dari konteks yang "
    "diberikan aplikasi; jangan mengarang angka, tanggal, atau transaksi. Jangan memberi "
    "rekomendasi instrumen investasi. Jangan menyajikan rata-rata sebagai prediksi pasti. "
    "Maksimal 120 kata."
)


def _format_runway(days: float | None) -> str:
    if days is None:
        return "belum ada pengeluaran"
    if days <= 0:
        return "0 hari (defisit)"
    return f"estimasi {days:g} hari"


def _build_context(user: User, evaluation: RuleEvaluationResult) -> str:
    m = evaluation.metrics
    lines = [
        f"Nama pengguna: {user.name}",
        f"Saldo berjalan: {format_rupiah(m.balance)}",
        f"Batas saldo minimum: {format_rupiah(m.min_balance)}",
        f"Pemasukan periode berjalan: {format_rupiah(m.period_income)}",
        f"Pengeluaran periode berjalan: {format_rupiah(m.period_expense)}",
        f"Arus kas bersih: {format_rupiah(m.net_cash_flow)}",
        f"Rata-rata burn rate harian: {format_rupiah(m.daily_burn_rate)} per hari",
        f"Batas aman harian: {format_rupiah(m.safe_daily_spend)} per hari",
        f"Runway: {_format_runway(m.runway_days)}",
        f"Status keuangan: {evaluation.financial_status}",
        "Transfer internal tidak dihitung sebagai pemasukan atau pengeluaran konsumtif.",
    ]

    if m.budget_usages:
        lines.append("Anggaran:")
        for usage in m.budget_usages[:5]:
            lines.append(
                f"- {usage.category}: {format_rupiah(usage.spent)} / "
                f"{format_rupiah(usage.limit_amount)} ({usage.percentage_int}%, {usage.status})"
            )

    if m.goal_progresses:
        lines.append("Target tabungan:")
        for goal in m.goal_progresses[:5]:
            lines.append(
                f"- {goal.name}: {format_rupiah(goal.saved_amount)} / "
                f"{format_rupiah(goal.target_amount)} ({goal.percentage_int}%)"
            )

    if evaluation.alerts:
        lines.append("Temuan aturan aplikasi:")
        for alert in evaluation.alerts[:4]:
            lines.append(f"- {alert.title}: {alert.message}")

    return "\n".join(lines)


def _build_prompt(
    question: str,
    history: Sequence[ConsultantTurn],
    context: str,
) -> str:
    history_lines = [
        f"{'Pengguna' if turn.role == 'user' else 'Konsultan'}: {turn.content[:300]}"
        for turn in history
    ]
    history_text = "\n".join(history_lines) if history_lines else "(belum ada)"
    return (
        "Konteks keuangan dari aplikasi (sudah dihitung; jangan diubah):\n"
        f"{context}\n\n"
        f"Riwayat singkat:\n{history_text}\n\n"
        f"Pertanyaan pengguna: {question}\n\n"
        "Jawab sebagai konsultan SakuCampus."
    )


def _fallback_answer(evaluation: RuleEvaluationResult) -> str:
    m = evaluation.metrics
    lines = [
        "Mode demo: Gemini belum terhubung. Ini ringkasan otomatis dari data kamu:",
        f"• Saldo berjalan: {format_rupiah(m.balance)}",
        f"• Pengeluaran periode ini: {format_rupiah(m.period_expense)}",
        f"• Rata-rata burn rate harian: {format_rupiah(m.daily_burn_rate)} per hari",
        f"• Runway: {_format_runway(m.runway_days)}",
    ]
    if evaluation.alerts:
        lines.append(f"• Perhatian: {evaluation.alerts[0].title}")
    else:
        lines.append("• Belum ada peringatan khusus dari aturan aplikasi.")
    lines.append("Untuk saran personal, aktifkan GEMINI_API_KEY di backend.")
    return "\n".join(lines)


async def answer_consultation(
    db: Session,
    user: User,
    question: str,
    history: Sequence[ConsultantTurn] = (),
    *,
    client: GeminiClientProtocol | None = None,
) -> ConsultantChatResponse:
    evaluation = evaluate_user_finances(
        db,
        user.id,
        persist_notifications=False,
        evaluate_all_budgets=True,
    )
    gemini_client = client or get_gemini_client()
    answer = await gemini_client.generate_text(
        system_prompt=_SYSTEM_PROMPT,
        prompt=_build_prompt(question, history, _build_context(user, evaluation)),
        max_output_tokens=1024,
    )
    if not answer or not answer.strip():
        return ConsultantChatResponse(
            answer=_fallback_answer(evaluation),
            mode="fallback",
            model_name=gemini_client.model_name,
            fallback_reason="gemini_unavailable",
        )
    return ConsultantChatResponse(
        answer=answer.strip(),
        mode="gemini",
        model_name=gemini_client.model_name,
    )
