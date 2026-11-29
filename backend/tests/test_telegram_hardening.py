from __future__ import annotations

import asyncio
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from itertools import count
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.models import TelegramPendingConfirmation, TelegramProcessedUpdate, Transaction
from app.modules.nlp.service import ParsedTransactionResult
from app.modules.telegram.client import set_telegram_client_override
from app.modules.telegram.pending import (
    CONFIRMATION_TTL,
    PendingConfirmation,
    clear_all_pending,
    get_pending,
    set_pending,
)
from app.modules.telegram.poller import TelegramPoller
from app.schemas.gemini import GeminiVerification

SECRET_HEADER = "X-Telegram-Bot-Api-Secret-Token"
_update_ids = count(5000)


@dataclass
class FakeTelegramClient:
    messages: list[tuple[int, str]] = field(default_factory=list)

    async def send_message(
        self,
        chat_id: int,
        text: str,
        *,
        parse_mode: str = "HTML",
    ) -> bool:
        self.messages.append((chat_id, text))
        return True

    async def get_updates(
        self,
        *,
        offset: int | None = None,
        timeout: int = 25,
    ) -> list[dict[str, Any]]:
        return []

    async def delete_webhook(self, *, drop_pending_updates: bool = False) -> bool:
        return True

    async def set_webhook(self, url: str, *, secret_token: str | None = None) -> bool:
        return True


def _update(tg_user_id: int, text: str, *, update_id: int | None = None) -> dict[str, Any]:
    return {
        "update_id": next(_update_ids) if update_id is None else update_id,
        "message": {
            "message_id": 1,
            "from": {"id": tg_user_id, "is_bot": False, "username": "hardening_user"},
            "chat": {"id": tg_user_id, "type": "private"},
            "text": text,
        },
    }


def _register_and_link(client, email: str, tg_user_id: int) -> dict[str, str]:
    registered = client.post(
        "/api/v1/auth/register",
        json={"name": "UAT User", "email": email, "password": "Password123"},
    )
    assert registered.status_code == 201
    headers = {"Authorization": f"Bearer {registered.json()['accessToken']}"}
    token = client.post("/api/v1/telegram/link-token", headers=headers).json()["token"]
    linked = client.post("/api/v1/telegram/webhook", json=_update(tg_user_id, f"/start {token}"))
    assert linked.status_code == 200
    return headers


def _settings_kwargs(**overrides: object) -> dict[str, object]:
    return {
        "database_url": "sqlite+pysqlite://",
        "jwt_secret": "x" * 32,
        "environment": "production",
        **overrides,
    }


def test_settings_production_requires_complete_telegram_config():
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(telegram_mode="webhook"))
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(telegram_mode="webhook", telegram_webhook_secret="secret"))
    with pytest.raises(ValidationError):
        Settings(
            **_settings_kwargs(
                telegram_mode="webhook", telegram_webhook_url="https://example.com/hook"
            )
        )
    with pytest.raises(ValidationError):
        Settings(
            **_settings_kwargs(
                telegram_mode="webhook",
                telegram_bot_token="token",
                telegram_webhook_secret="secret",
                telegram_webhook_url="http://example.com/hook",
            )
        )
    with pytest.raises(ValidationError):
        Settings(**_settings_kwargs(telegram_mode="polling"))

    webhook = Settings(
        **_settings_kwargs(
            telegram_mode="webhook",
            telegram_bot_token="token",
            telegram_webhook_secret="secret",
            telegram_webhook_url="https://example.com/hook",
        )
    )
    polling = Settings(**_settings_kwargs(telegram_mode="polling", telegram_bot_token="token"))
    assert webhook.is_production is True
    assert polling.is_production is True
    assert Settings(**_settings_kwargs(environment="development")).is_production is False


def test_production_webhook_rejects_missing_or_wrong_secret(client, monkeypatch):
    set_telegram_client_override(FakeTelegramClient())
    settings = get_settings()
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "telegram_mode", "webhook")
    monkeypatch.setattr(settings, "telegram_bot_token", "token")
    monkeypatch.setattr(settings, "telegram_webhook_secret", "secret")
    monkeypatch.setattr(settings, "telegram_webhook_url", "https://example.com/hook")

    payload = _update(61001, "/saldo")
    assert client.post("/api/v1/telegram/webhook", json=payload).status_code == 403
    assert (
        client.post(
            "/api/v1/telegram/webhook",
            headers={SECRET_HEADER: "wrong"},
            json=payload,
        ).status_code
        == 403
    )
    ok = client.post(
        "/api/v1/telegram/webhook",
        headers={SECRET_HEADER: "secret"},
        json=payload,
    )
    assert ok.status_code == 200


@pytest.mark.parametrize(
    ("mode", "token"),
    [("polling", "token"), ("webhook", None)],
)
def test_production_webhook_gate_rejects_non_webhook_mode(client, monkeypatch, mode, token):
    set_telegram_client_override(FakeTelegramClient())
    settings = get_settings()
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "telegram_mode", mode)
    monkeypatch.setattr(settings, "telegram_bot_token", token)
    monkeypatch.setattr(settings, "telegram_webhook_secret", "secret")
    monkeypatch.setattr(settings, "telegram_webhook_url", "https://example.com/hook")

    response = client.post(
        "/api/v1/telegram/webhook",
        headers={SECRET_HEADER: "secret"},
        json=_update(62001, "/saldo"),
    )
    assert response.status_code in {409, 503}
    assert "detail" in response.json()


def test_duplicate_update_id_does_not_duplicate_transaction_or_response(client, db_session):
    fake = FakeTelegramClient()
    set_telegram_client_override(fake)
    headers = _register_and_link(client, "dup@example.com", 63001)
    fake.messages.clear()

    payload = _update(63001, "makan siang ayam bakar 25rb", update_id=712345)
    assert client.post("/api/v1/telegram/webhook", json=payload).status_code == 200
    assert len(fake.messages) == 1
    assert client.post("/api/v1/telegram/webhook", json=payload).status_code == 200
    assert len(fake.messages) == 1

    transactions = client.get("/api/v1/transactions", headers=headers).json()
    assert len(transactions) == 1
    assert db_session.get(TelegramProcessedUpdate, 712345) is not None
    assert db_session.scalars(select(Transaction)).all()[0].source == "telegram"


def test_pending_confirmation_survives_cache_clear_and_new_session(db_session):
    created_at = datetime.now(UTC).replace(microsecond=0)
    parsed = ParsedTransactionResult(
        raw_text="makan siang 25rb",
        amount=25000,
        type="expense",
        category="Kebutuhan Primer",
        description="makan siang",
        confidence=0.42,
        needs_confirmation=True,
        model_name="local-parser",
    )
    verification = GeminiVerification(
        intent="transaction",
        type="expense",
        category="Kebutuhan Primer",
        suggested_amount=30000,
        description="makan siang lengkap",
        confidence=0.91,
        reason="verified",
    )
    pending = PendingConfirmation(
        raw_text="makan siang 25rb",
        parsed=parsed,
        verification=verification,
        verification_model="gemini-uat",
        created_at=created_at,
    )
    set_pending(db_session, 64001, pending)
    db_session.expunge_all()

    clear_all_pending()
    assert (
        db_session.scalar(
            select(TelegramPendingConfirmation).where(
                TelegramPendingConfirmation.telegram_user_id == 64001
            )
        )
        is not None
    )

    with Session(bind=db_session.get_bind(), expire_on_commit=False) as fresh_db:
        restored = get_pending(fresh_db, 64001)
    assert restored is not None
    assert restored.raw_text == pending.raw_text
    assert restored.parsed == pending.parsed
    assert restored.verification == pending.verification
    assert restored.verification_model == pending.verification_model
    assert restored.created_at == pending.created_at

    expired = replace(pending, created_at=created_at - CONFIRMATION_TTL - timedelta(minutes=1))
    set_pending(db_session, 64002, expired)
    assert get_pending(db_session, 64002) is None


def test_poller_dedups_and_advances_offset_only_after_handler_success(monkeypatch):
    poller = TelegramPoller(client=FakeTelegramClient())
    payload = _update(65001, "makan 20rb", update_id=723456)
    calls = 0

    async def flaky_handler(db, update, client) -> None:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("handler failed")

    monkeypatch.setattr("app.modules.telegram.poller.handle_telegram_update", flaky_handler)

    with pytest.raises(RuntimeError):
        asyncio.run(poller._process_updates([payload]))
    assert poller._offset is None

    asyncio.run(poller._process_updates([payload]))
    assert poller._offset == 723457
    asyncio.run(poller._process_updates([payload]))
    assert poller._offset == 723457
    assert calls == 2


def test_pending_is_scoped_by_telegram_user_id(client, db_session):
    first = PendingConfirmation(
        raw_text="makan 20rb",
        parsed=ParsedTransactionResult(
            raw_text="makan 20rb",
            amount=20000,
            type="expense",
            category="Kebutuhan Primer",
            description="makan",
            confidence=0.42,
            needs_confirmation=True,
            model_name="local-parser",
        ),
        verification=GeminiVerification(intent="transaction", confidence=0.9),
        verification_model="gemini-uat",
        created_at=datetime.now(UTC),
    )
    set_pending(db_session, 66001, first)
    assert get_pending(db_session, 66002) is None
    assert get_pending(db_session, 66001) == first
    assert (
        db_session.scalar(
            select(TelegramPendingConfirmation.telegram_user_id).where(
                TelegramPendingConfirmation.telegram_user_id == 66001
            )
        )
        == 66001
    )
