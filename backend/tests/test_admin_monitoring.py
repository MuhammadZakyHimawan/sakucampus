from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from starlette.requests import Request

from app.config import get_settings
from app.models import SecurityLog
from app.services import ai_monitoring_service, security_log_service


@pytest.fixture
def settings_override():
    settings = get_settings()
    keys = (
        "admin_emails",
        "trusted_proxies",
        "gemini_api_key",
        "gemini_input_cost_per_1m",
        "gemini_output_cost_per_1m",
    )
    original = {key: getattr(settings, key) for key in keys}
    settings.admin_emails = "admin@example.com"
    settings.trusted_proxies = ""
    settings.gemini_api_key = None
    settings.gemini_input_cost_per_1m = 0.0
    settings.gemini_output_cost_per_1m = 0.0
    yield settings
    for key, value in original.items():
        setattr(settings, key, value)


def register_and_login(client, email: str, name: str = "Admin") -> dict[str, str]:
    registered = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "Password123"},
    )
    assert registered.status_code == 201
    logged_in = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Password123"},
    )
    assert logged_in.status_code == 200
    return {"Authorization": f"Bearer {logged_in.json()['accessToken']}"}


def build_request(peer: str, headers: dict[str, str]) -> Request:
    return Request(
        {
            "type": "http",
            "client": (peer, 1234),
            "headers": [(key.lower().encode(), value.encode()) for key, value in headers.items()],
        }
    )


def test_ip_resolver_trusts_forwarded_header_only_from_known_proxy():
    request = build_request(
        "10.0.0.1",
        {"X-Forwarded-For": "203.0.113.9, 198.51.100.4"},
    )

    assert security_log_service.resolve_client_ip(request, trusted_proxies=set()) == "10.0.0.1"
    assert (
        security_log_service.resolve_client_ip(request, trusted_proxies={"10.0.0.1"})
        == "203.0.113.9"
    )
    assert (
        security_log_service.resolve_client_ip(request, trusted_proxies={"10.0.0.2"}) == "10.0.0.1"
    )


def test_device_parser_uses_user_agent_without_extra_dependency():
    device = security_log_service.parse_device(
        "Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    )
    assert "Chrome" in device
    assert "Windows" in device
    assert security_log_service.parse_device(None) == "Perangkat tidak diketahui"


def test_estimated_cost_uses_configured_token_rates(settings_override):
    settings_override.gemini_input_cost_per_1m = 2.0
    settings_override.gemini_output_cost_per_1m = 6.0

    assert ai_monitoring_service.calculate_estimated_cost(1_000_000, 500_000) == 5.0


def test_admin_endpoints_reject_non_admin(settings_override, client):
    headers = register_and_login(client, "student@example.com", "Mahasiswa")

    for path in (
        "/api/v1/admin/ai/monitoring/summary",
        "/api/v1/admin/ai/monitoring/logs",
        "/api/v1/admin/security/summary",
        "/api/v1/admin/security/logs",
    ):
        assert client.get(path, headers=headers).status_code == 403

    assert (
        client.post(
            "/api/v1/admin/ai/gemini/test",
            headers=headers,
            json={"prompt": "halo"},
        ).status_code
        == 403
    )


def test_security_log_records_login_logout_with_actor_and_target(
    settings_override,
    client,
):
    headers = register_and_login(client, "admin@example.com")

    failed = client.post(
        "/api/v1/auth/login",
        json={"email": "target@example.com", "password": "wrong1234"},
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0) Chrome/120.0 Safari/537.36",
        },
    )
    assert failed.status_code == 401

    logged_out = client.post("/api/v1/auth/logout", headers=headers)
    assert logged_out.status_code == 204

    response = client.get(
        "/api/v1/admin/security/logs",
        headers=headers,
        params={"days": 1},
    )
    assert response.status_code == 200
    items = response.json()["items"]

    failed_login = next(item for item in items if item["event"] == "login_failed")
    assert failed_login["status"] == "failure"
    assert failed_login["actorEmail"] is None
    assert failed_login["targetEmail"] == "target@example.com"
    assert failed_login["failureReason"] == "invalid_credentials"
    assert failed_login["ipAddress"]
    assert "Chrome" in failed_login["device"]

    logout = next(item for item in items if item["event"] == "logout")
    assert logout["status"] == "success"
    assert logout["actorEmail"] == "admin@example.com"
    assert logout["targetEmail"] == "admin@example.com"

    summary = client.get(
        "/api/v1/admin/security/summary",
        headers=headers,
        params={"days": 1},
    )
    assert summary.status_code == 200
    assert summary.json()["failedLoginCount"] >= 1


def test_nlp_parse_is_recorded_in_ai_monitoring(settings_override, client):
    headers = register_and_login(client, "admin@example.com")

    parsed = client.post(
        "/api/v1/nlp/parse",
        headers=headers,
        json={"text": "kopi susu 20k"},
    )
    assert parsed.status_code == 200

    summary = client.get(
        "/api/v1/admin/ai/monitoring/summary",
        headers=headers,
        params={"days": 1},
    )
    assert summary.status_code == 200
    body = summary.json()
    assert body["totalRequests"] >= 1
    assert body["successRate"] == 1.0
    assert any(group["key"] == "nlp_local" for group in body["bySource"])

    logs = client.get(
        "/api/v1/admin/ai/monitoring/logs",
        headers=headers,
        params={"days": 1, "source": "nlp_local"},
    )
    assert logs.status_code == 200
    assert any(
        item["operation"] == "nlp_parse" and item["success"] for item in logs.json()["items"]
    )


def test_gemini_test_failure_is_recorded_without_leaking_key(settings_override, client):
    headers = register_and_login(client, "admin@example.com")

    response = client.post(
        "/api/v1/admin/ai/gemini/test",
        headers=headers,
        json={"prompt": "halo"},
    )
    assert response.status_code == 502
    assert "GEMINI_API_KEY" in response.json()["detail"]

    logs = client.get(
        "/api/v1/admin/ai/monitoring/logs",
        headers=headers,
        params={"days": 1, "status": "failure"},
    )
    assert logs.status_code == 200
    failed = logs.json()["items"][0]
    assert failed["source"] == "gemini"
    assert failed["operation"] == "gemini_test"
    assert failed["errorType"] == "missing_api_key"


def test_cleanup_old_logs_removes_records_past_retention(settings_override, db_session):
    stale = SecurityLog(
        event="logout",
        status="success",
        created_at=datetime.now(UTC) - timedelta(days=200),
    )
    db_session.add(stale)
    db_session.commit()

    deleted = security_log_service.cleanup_old_logs(db_session)

    assert deleted == 1
