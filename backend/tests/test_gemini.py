from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from typing import Any

from app.modules.gemini.client import set_gemini_client_override
from app.modules.gemini.verifier import verify_transaction_text
from app.modules.telegram.client import set_telegram_client_override


@dataclass
class FakeGeminiClient:
    responses: list[str | None] = field(default_factory=list)
    calls: list[dict[str, Any]] = field(default_factory=list)
    model_name: str = "fake-gemini"

    async def generate_text(
        self,
        *,
        system_prompt: str,
        prompt: str,
        json_mode: bool = False,
        max_output_tokens: int = 512,
    ) -> str | None:
        self.calls.append(
            {
                "system_prompt": system_prompt,
                "prompt": prompt,
                "json_mode": json_mode,
                "max_output_tokens": max_output_tokens,
            }
        )
        if not self.responses:
            return None
        return self.responses.pop(0)


@dataclass
class FakeTelegramClient:
    messages: list[tuple[int, str]] = field(default_factory=list)

    async def get_me(self) -> dict[str, Any] | None:
        return {"id": 999, "is_bot": True}

    async def get_updates(
        self,
        *,
        offset: int | None = None,
        timeout: int = 25,
    ) -> list[dict[str, Any]]:
        return []

    async def send_message(
        self,
        chat_id: int,
        text: str,
        *,
        parse_mode: str = "HTML",
    ) -> bool:
        self.messages.append((chat_id, text))
        return True

    async def send_document(
        self,
        chat_id: int,
        filename: str,
        content_bytes: bytes,
        *,
        caption: str | None = None,
        parse_mode: str = "HTML",
    ) -> bool:
        return True

    async def set_webhook(self, url: str, *, secret_token: str | None = None) -> bool:
        return True

    async def delete_webhook(self, *, drop_pending_updates: bool = False) -> bool:
        return True


def _register_user(client, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"name": "Gemini Mahasiswa", "email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def _link_telegram(client, headers: dict[str, str], telegram_user_id: int) -> None:
    token = client.post("/api/v1/telegram/link-token", headers=headers).json()["token"]
    update = {
        "message": {
            "from": {"id": telegram_user_id, "is_bot": False, "username": "gemini_mhs"},
            "chat": {"id": telegram_user_id, "type": "private"},
            "text": f"/start {token}",
        }
    }
    client.post("/api/v1/telegram/webhook", json=update)


def _private_update(telegram_user_id: int, text: str) -> dict[str, Any]:
    return {
        "message": {
            "from": {"id": telegram_user_id, "is_bot": False, "username": "gemini_mhs"},
            "chat": {"id": telegram_user_id, "type": "private"},
            "text": text,
        }
    }


def test_verifier_parses_strict_json_and_constrains_categories():
    fake = FakeGeminiClient(
        responses=[
            "```json\n"
            + json.dumps(
                {
                    "intent": "transaction",
                    "type": "income",
                    "category": "Uang Saku",
                    "suggested_amount": 20000,
                    "description": "Kiriman ortu",
                    "confidence": 0.91,
                    "reason": "kiriman ortu",
                }
            )
            + "\n```"
        ]
    )

    outcome = asyncio.run(verify_transaction_text("kiriman ortu 20rb", client=fake))

    assert outcome.used_gemini is True
    assert outcome.model_name == "fake-gemini"
    assert outcome.verification is not None
    assert outcome.verification.type == "income"
    assert outcome.verification.category == "Uang Saku"
    assert outcome.verification.suggested_amount == 20000
    assert fake.calls[0]["json_mode"] is True
    assert "category" in fake.calls[0]["prompt"]


def test_verifier_rejects_invalid_category_and_disabled_client():
    fake = FakeGeminiClient(
        responses=[
            json.dumps(
                {
                    "intent": "transaction",
                    "type": "expense",
                    "category": "Makanan",
                    "confidence": 0.9,
                }
            )
        ]
    )
    invalid = asyncio.run(verify_transaction_text("makan 20rb", client=fake))
    assert invalid.verification is None
    assert invalid.used_gemini is False

    disabled = FakeGeminiClient(responses=[None])
    outcome = asyncio.run(verify_transaction_text("makan 20rb", client=disabled))
    assert outcome.verification is None
    assert outcome.used_gemini is False


def test_consultant_endpoint_uses_gemini_context_and_requires_auth(client):
    assert client.post("/api/v1/consultant/chat", json={"message": "halo"}).status_code == 401

    headers = _register_user(client, "consultant@example.com")
    fake = FakeGeminiClient(responses=["Coba catat pengeluaran harianmu."])
    set_gemini_client_override(fake)

    res = client.post(
        "/api/v1/consultant/chat",
        headers=headers,
        json={
            "message": "Bagaimana cara menghemat?",
            "history": [{"role": "user", "content": "Saldo saya berapa?"}],
        },
    )

    assert res.status_code == 200
    body = res.json()
    assert body["answer"] == "Coba catat pengeluaran harianmu."
    assert body["mode"] == "gemini"
    assert body["modelName"] == "fake-gemini"
    prompt = fake.calls[0]["prompt"]
    assert "Saldo berjalan" in prompt
    assert "Riwayat singkat" in prompt
    assert "Saldo saya berapa?" in prompt


def test_consultant_endpoint_falls_back_when_gemini_unavailable(client):
    headers = _register_user(client, "fallback@example.com")

    res = client.post(
        "/api/v1/consultant/chat",
        headers=headers,
        json={"message": "Apa kabar keuanganku?"},
    )

    assert res.status_code == 200
    body = res.json()
    assert body["mode"] == "fallback"
    assert "Mode demo" in body["answer"]
    assert body["modelName"] == "gemini-3.1-flash-lite"


def test_telegram_conflict_asks_confirmation_then_uses_gemini(client):
    fake_tg = FakeTelegramClient()
    set_telegram_client_override(fake_tg)
    fake_gemini = FakeGeminiClient(
        responses=[
            json.dumps(
                {
                    "intent": "transaction",
                    "type": "income",
                    "category": "Uang Saku",
                    "suggested_amount": 20000,
                    "description": "Kiriman ortu",
                    "confidence": 0.9,
                    "reason": "kiriman ortu",
                }
            )
        ]
    )
    set_gemini_client_override(fake_gemini)

    headers = _register_user(client, "conflict@example.com")
    _link_telegram(client, headers, 555001)
    fake_tg.messages.clear()

    client.post(
        "/api/v1/telegram/webhook",
        json=_private_update(555001, "makan siang ayam bakar 20rb"),
    )
    assert "perlu konfirmasi" in fake_tg.messages[-1][1]
    assert "Parser lokal" in fake_tg.messages[-1][1]
    assert "Gemini" in fake_tg.messages[-1][1]
    assert client.get("/api/v1/transactions", headers=headers).json() == []

    client.post("/api/v1/telegram/webhook", json=_private_update(555001, "2"))
    transactions = client.get("/api/v1/transactions", headers=headers).json()
    assert len(transactions) == 1
    assert transactions[0]["type"] == "income"
    assert transactions[0]["category"] == "Uang Saku"
    assert transactions[0]["amount"] == 20000


def test_telegram_consultation_intent_uses_consultant_without_recording(client):
    fake_tg = FakeTelegramClient()
    set_telegram_client_override(fake_tg)
    fake_gemini = FakeGeminiClient(
        responses=[
            json.dumps(
                {
                    "intent": "consultation",
                    "type": None,
                    "category": None,
                    "confidence": 0.93,
                    "reason": "pertanyaan",
                }
            ),
            "Ringkasan keuanganmu terlihat aman.",
        ]
    )
    set_gemini_client_override(fake_gemini)

    headers = _register_user(client, "teleconsult@example.com")
    _link_telegram(client, headers, 666001)
    fake_tg.messages.clear()

    client.post(
        "/api/v1/telegram/webhook",
        json=_private_update(666001, "bagaimana cara menghemat uang saku?"),
    )

    assert "Konsultan SakuCampus" in fake_tg.messages[-1][1]
    assert "Ringkasan keuanganmu terlihat aman." in fake_tg.messages[-1][1]
    assert client.get("/api/v1/transactions", headers=headers).json() == []


def test_telegram_konsultan_command_is_in_help(client):
    fake_tg = FakeTelegramClient()
    set_telegram_client_override(fake_tg)
    fake_gemini = FakeGeminiClient(responses=["Buat anggaran mingguan dulu."])
    set_gemini_client_override(fake_gemini)

    headers = _register_user(client, "konsultancmd@example.com")
    _link_telegram(client, headers, 777001)
    fake_tg.messages.clear()

    client.post("/api/v1/telegram/webhook", json=_private_update(777001, "/bantuan"))
    assert "/konsultan" in fake_tg.messages[-1][1]

    client.post(
        "/api/v1/telegram/webhook",
        json=_private_update(777001, "/konsultan cara menghemat?"),
    )
    assert "Buat anggaran mingguan dulu." in fake_tg.messages[-1][1]
