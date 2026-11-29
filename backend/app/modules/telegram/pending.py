from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import TelegramPendingConfirmation
from app.modules.nlp.service import ParsedTransactionResult
from app.schemas.gemini import GeminiVerification

CONFIRMATION_TTL = timedelta(minutes=5)


@dataclass(frozen=True, slots=True)
class PendingConfirmation:
    raw_text: str
    parsed: ParsedTransactionResult
    verification: GeminiVerification
    verification_model: str
    created_at: datetime


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def _parsed_to_json(parsed: ParsedTransactionResult) -> str:
    return json.dumps(asdict(parsed), ensure_ascii=False)


def _parsed_from_json(payload: str) -> ParsedTransactionResult:
    values: dict[str, Any] = json.loads(payload)
    return ParsedTransactionResult(**values)


def _pending_from_row(row: TelegramPendingConfirmation) -> PendingConfirmation:
    return PendingConfirmation(
        raw_text=row.raw_text,
        parsed=_parsed_from_json(row.parsed_json),
        verification=GeminiVerification.model_validate_json(row.verification_json),
        verification_model=row.verification_model,
        created_at=_ensure_utc(row.created_at),
    )


def set_pending(db: Session, telegram_user_id: int, pending: PendingConfirmation) -> None:
    row = db.get(TelegramPendingConfirmation, telegram_user_id)
    if row is None:
        row = TelegramPendingConfirmation(telegram_user_id=telegram_user_id)
        db.add(row)
    row.raw_text = pending.raw_text
    row.parsed_json = _parsed_to_json(pending.parsed)
    row.verification_json = pending.verification.model_dump_json()
    row.verification_model = pending.verification_model
    row.created_at = pending.created_at
    db.commit()


def get_pending(db: Session, telegram_user_id: int) -> PendingConfirmation | None:
    row = db.get(TelegramPendingConfirmation, telegram_user_id)
    if row is None:
        return None
    if datetime.now(UTC) - _ensure_utc(row.created_at) > CONFIRMATION_TTL:
        db.delete(row)
        db.commit()
        return None
    return _pending_from_row(row)


def pop_pending(db: Session, telegram_user_id: int) -> PendingConfirmation | None:
    pending = get_pending(db, telegram_user_id)
    if pending is not None:
        clear_pending(db, telegram_user_id)
    return pending


def clear_pending(db: Session, telegram_user_id: int) -> None:
    row = db.get(TelegramPendingConfirmation, telegram_user_id)
    if row is not None:
        db.delete(row)
        db.commit()


def clear_all_pending(db: Session | None = None) -> None:
    if db is None:
        return
    db.execute(delete(TelegramPendingConfirmation))
    db.commit()
