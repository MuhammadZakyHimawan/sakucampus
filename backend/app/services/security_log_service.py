from __future__ import annotations

import ipaddress
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import Request
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import SecurityLog
from app.schemas.admin_monitoring import (
    SecurityEvent,
    SecurityLogOut,
    SecurityLogsOut,
    SecuritySummaryOut,
)

_BROWSER_PATTERNS: tuple[tuple[str, str], ...] = (
    ("Edge", "Edg/"),
    ("Firefox", "Firefox/"),
    ("Chrome", "Chrome/"),
    ("Safari", "Safari/"),
    ("Postman", "PostmanRuntime/"),
    ("curl", "curl/"),
)

_OS_PATTERNS: tuple[tuple[str, str], ...] = (
    ("Windows", "Windows"),
    ("Android", "Android"),
    ("iPhone", "iPhone"),
    ("iPad", "iPad"),
    ("macOS", "Mac OS"),
    ("Linux", "Linux"),
)


def _valid_ip(value: str) -> str | None:
    try:
        ipaddress.ip_address(value)
    except ValueError:
        return None
    return value


def resolve_client_ip(
    request: Request,
    *,
    trusted_proxies: set[str] | None = None,
) -> str | None:
    trusted = get_settings().trusted_proxy_set if trusted_proxies is None else trusted_proxies
    peer = request.client.host if request.client else None

    if peer and peer in trusted:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            for candidate in forwarded.split(","):
                normalized = candidate.strip()
                valid = _valid_ip(normalized)
                if valid is not None:
                    return valid

    return peer


def parse_device(user_agent: str | None) -> str:
    if not user_agent or not user_agent.strip():
        return "Perangkat tidak diketahui"

    agent = user_agent.strip()
    browser = next(
        (name for name, pattern in _BROWSER_PATTERNS if pattern in agent),
        "Browser",
    )
    operating_system = next(
        (name for name, pattern in _OS_PATTERNS if pattern in agent),
        "OS tidak dikenal",
    )
    return f"{browser} · {operating_system}"[:255]


def record_event(
    db: Session,
    *,
    event: SecurityEvent,
    request: Request,
    actor_user_id: object | None = None,
    actor_email: str | None = None,
    target_email: str | None = None,
    failure_reason: str | None = None,
) -> SecurityLog:
    log = SecurityLog(
        event=event,
        status="failure" if event == "login_failed" else "success",
        actor_user_id=actor_user_id,
        actor_email=actor_email.strip().lower() if actor_email else None,
        target_email=target_email.strip().lower() if target_email else None,
        ip_address=resolve_client_ip(request),
        user_agent=request.headers.get("user-agent"),
        failure_reason=failure_reason,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def cleanup_old_logs(db: Session) -> int:
    retention_days = get_settings().security_log_retention_days
    cutoff = datetime.now(UTC) - timedelta(days=retention_days)
    deleted = (
        db.query(SecurityLog)
        .filter(SecurityLog.created_at < cutoff)
        .delete(synchronize_session=False)
    )
    db.commit()
    return deleted


def _conditions(
    *,
    days: int,
    event: SecurityEvent | None,
    status: Literal["success", "failure"] | None,
    search: str | None,
) -> list[object]:
    since = datetime.now(UTC) - timedelta(days=days)
    conditions: list[object] = [SecurityLog.created_at >= since]
    if event:
        conditions.append(SecurityLog.event == event)
    if status:
        conditions.append(SecurityLog.status == status)
    if search:
        needle = f"%{search.strip().lower()}%"
        conditions.append(
            or_(
                func.lower(SecurityLog.actor_email).like(needle),
                func.lower(SecurityLog.target_email).like(needle),
                func.lower(SecurityLog.ip_address).like(needle),
            )
        )
    return conditions


def get_summary(
    db: Session,
    *,
    days: int = 90,
) -> SecuritySummaryOut:
    conditions = _conditions(days=days, event=None, status=None, search=None)
    logs = list(db.scalars(select(SecurityLog).where(*conditions)).all())
    success = sum(1 for log in logs if log.status == "success")
    failure = sum(1 for log in logs if log.status == "failure")
    return SecuritySummaryOut(
        total_events=len(logs),
        success_count=success,
        failure_count=failure,
        failed_login_count=sum(1 for log in logs if log.event == "login_failed"),
    )


def list_logs(
    db: Session,
    *,
    days: int = 90,
    event: SecurityEvent | None = None,
    status: Literal["success", "failure"] | None = None,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> SecurityLogsOut:
    conditions = _conditions(days=days, event=event, status=status, search=search)
    total = db.scalar(select(func.count()).select_from(SecurityLog).where(*conditions)) or 0
    logs = list(
        db.scalars(
            select(SecurityLog)
            .where(*conditions)
            .order_by(SecurityLog.created_at.desc(), SecurityLog.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
    )
    items = [
        SecurityLogOut(
            id=log.id,
            created_at=log.created_at,
            event=log.event,
            status=log.status,
            actor_email=log.actor_email,
            target_email=log.target_email,
            ip_address=log.ip_address,
            device=parse_device(log.user_agent),
            failure_reason=log.failure_reason,
        )
        for log in logs
    ]
    return SecurityLogsOut(items=items, total=total, limit=limit, offset=offset)
