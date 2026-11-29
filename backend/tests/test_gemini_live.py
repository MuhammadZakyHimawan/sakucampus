from __future__ import annotations

import asyncio
import json

import httpx

from app.modules.gemini.client import GeminiHttpClient, set_gemini_client_override
from app.modules.gemini.verifier import verify_transaction_text


def _success_payload(text: str) -> dict[str, object]:
    return {
        "candidates": [
            {
                "content": {"parts": [{"text": text}]},
                "finishReason": "STOP",
            }
        ]
    }


class RecordingGeminiClient:
    model_name = "fake-gemini"

    def __init__(self, response: str | None) -> None:
        self.response = response
        self.calls: list[int] = []

    async def generate_text(
        self,
        *,
        system_prompt: str,
        prompt: str,
        json_mode: bool = False,
        max_output_tokens: int = 512,
    ) -> str | None:
        self.calls.append(max_output_tokens)
        return self.response


def _register_user(client, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"name": "Gemini Live Test", "email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['accessToken']}"}


def test_http_client_sends_api_key_header_and_gemini_3_generation_config():
    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["key"] = request.headers.get("x-goog-api-key")
        captured["payload"] = json.loads(request.content)
        return httpx.Response(200, json=_success_payload("Ringkas"))

    client = GeminiHttpClient(
        "test-secret-key",
        model="gemini-3.1-flash-lite",
        timeout_seconds=5,
        _transport=httpx.MockTransport(handler),
        _backoff_seconds=0,
    )
    text = asyncio.run(
        client.generate_text(
            system_prompt="sistem",
            prompt="prompt",
            json_mode=True,
            max_output_tokens=768,
        )
    )

    assert text == "Ringkas"
    assert captured["key"] == "test-secret-key"
    assert "test-secret-key" not in str(captured["url"])
    assert "?" not in str(captured["url"])
    payload = captured["payload"]
    assert isinstance(payload, dict)
    generation_config = payload["generationConfig"]
    assert isinstance(generation_config, dict)
    assert generation_config["thinkingLevel"] == "MINIMAL"
    assert generation_config["maxOutputTokens"] >= 768


def test_http_client_returns_none_when_max_tokens_leaves_no_text():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {"parts": [{"text": ""}]},
                        "finishReason": "MAX_TOKENS",
                    }
                ]
            },
        )

    client = GeminiHttpClient(
        "test-secret-key",
        model="gemini-3.1-flash-lite",
        timeout_seconds=5,
        _transport=httpx.MockTransport(handler),
        _backoff_seconds=0,
    )

    assert asyncio.run(client.generate_text(system_prompt="sistem", prompt="prompt")) is None


def test_http_client_retries_429_then_succeeds():
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(429, json={"error": "rate limited"})
        return httpx.Response(200, json=_success_payload("Berhasil"))

    client = GeminiHttpClient(
        "test-secret-key",
        model="gemini-3.1-flash-lite",
        timeout_seconds=5,
        _transport=httpx.MockTransport(handler),
        _backoff_seconds=0.001,
    )

    assert asyncio.run(client.generate_text(system_prompt="sistem", prompt="prompt")) == "Berhasil"
    assert calls == 2


def test_callers_request_larger_token_budgets(client):
    verifier_client = RecordingGeminiClient(
        json.dumps({"intent": "unclear", "confidence": 0.7, "reason": "singkat"})
    )
    outcome = asyncio.run(verify_transaction_text("halo", client=verifier_client))

    assert outcome.used_gemini is True
    assert verifier_client.calls[0] >= 768

    consultant_client = RecordingGeminiClient("Jawaban singkat.")
    set_gemini_client_override(consultant_client)
    headers = _register_user(client, "live-budget@example.com")
    res = client.post(
        "/api/v1/consultant/chat",
        headers=headers,
        json={"message": "Apa kabarnya?"},
    )

    assert res.status_code == 200
    assert res.json()["mode"] == "gemini"
    assert consultant_client.calls[0] >= 768


def test_consultant_fallback_includes_reason(client):
    headers = _register_user(client, "live-fallback@example.com")
    set_gemini_client_override(RecordingGeminiClient(None))

    res = client.post(
        "/api/v1/consultant/chat",
        headers=headers,
        json={"message": "Apa kabarnya?"},
    )

    assert res.status_code == 200
    body = res.json()
    assert body["mode"] == "fallback"
    assert body["fallbackReason"] == "gemini_unavailable"
