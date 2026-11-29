from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import TelegramProcessedUpdate


def extract_update_id(update: dict[str, Any]) -> int | None:
    update_id = update.get("update_id")
    if isinstance(update_id, bool) or not isinstance(update_id, int):
        return None
    return update_id


def is_update_processed(db: Session, update_id: int) -> bool:
    return db.get(TelegramProcessedUpdate, update_id) is not None


def mark_update_processed(db: Session, update_id: int) -> None:
    if is_update_processed(db, update_id):
        return
    db.add(TelegramProcessedUpdate(update_id=update_id, processed_at=datetime.now(UTC)))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
