from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Literal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AiUsageLog, User
from app.schemas.admin_monitoring import (
    AiMonitoringLogsOut,
    AiMonitoringSummaryOut,
    AiUsageGroupOut,
    AiUsageLogOut,
)


def _success_rate(success: int, total: int) -> float:
    if total == 0:
        return 0.0
    return round(success / total, 4)


def calculate_estimated_cost(tokens_in: int, tokens_out: int) -> float:
    settings = get_settings()
    cost = (
        Decimal(tokens_in) * Decimal(str(settings.gemini_input_cost_per_1m))
        + Decimal(tokens_out) * Decimal(str(settings.gemini_output_cost_per_1m))
    ) / Decimal(1_000_000)
    return float(cost.quantize(Decimal("0.000001")))


def record_usage(
    db: Session,
    *,
    source: str,
    operation: str,
    model_name: str,
    actor_user_id: object | None = None,
    success: bool = True,
    tokens_in: int = 0,
    tokens_out: int = 0,
    estimated_cost: float | None = None,
    error_type: str | None = None,
) -> AiUsageLog:
    log = AiUsageLog(
        source=source,
        operation=operation,
        model_name=model_name,
        actor_user_id=actor_user_id,
        success=success,
        tokens_in=tokens_in,
        tokens_out=tokens_out,
        estimated_cost=(
            calculate_estimated_cost(tokens_in, tokens_out)
            if estimated_cost is None
            else estimated_cost
        ),
        error_type=error_type,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def _conditions(
    *,
    days: int,
    source: str | None,
    status: Literal["success", "failure"] | None,
    operation: str | None,
) -> list[object]:
    since = datetime.now(UTC) - timedelta(days=days)
    conditions: list[object] = [AiUsageLog.created_at >= since]
    if source:
        conditions.append(AiUsageLog.source == source)
    if status:
        conditions.append(AiUsageLog.success == (status == "success"))
    if operation:
        conditions.append(AiUsageLog.operation == operation)
    return conditions


def get_summary(
    db: Session,
    *,
    days: int = 30,
    source: str | None = None,
) -> AiMonitoringSummaryOut:
    conditions = _conditions(days=days, source=source, status=None, operation=None)
    logs = list(db.scalars(select(AiUsageLog).where(*conditions)).all())

    total = len(logs)
    success = sum(1 for log in logs if log.success)
    tokens_in = sum(log.tokens_in for log in logs)
    tokens_out = sum(log.tokens_out for log in logs)
    cost = sum(float(log.estimated_cost or 0) for log in logs)

    source_groups: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {"requests": 0, "success": 0, "tokens": 0, "cost": 0.0}
    )
    model_groups: dict[str, dict[str, float | int]] = defaultdict(
        lambda: {"requests": 0, "success": 0, "tokens": 0, "cost": 0.0}
    )

    for log in logs:
        log_cost = float(log.estimated_cost or 0)
        log_tokens = log.tokens_in + log.tokens_out
        for groups, key in ((source_groups, log.source), (model_groups, log.model_name)):
            groups[key]["requests"] += 1
            groups[key]["success"] += 1 if log.success else 0
            groups[key]["tokens"] += log_tokens
            groups[key]["cost"] += log_cost

    def build_groups(groups: dict[str, dict[str, float | int]]) -> list[AiUsageGroupOut]:
        return [
            AiUsageGroupOut(
                key=key,
                requests=int(values["requests"]),
                success_rate=_success_rate(int(values["success"]), int(values["requests"])),
                tokens=int(values["tokens"]),
                estimated_cost=round(float(values["cost"]), 6),
            )
            for key, values in sorted(groups.items())
        ]

    return AiMonitoringSummaryOut(
        total_requests=total,
        successful_requests=success,
        failed_requests=total - success,
        success_rate=_success_rate(success, total),
        total_tokens_in=tokens_in,
        total_tokens_out=tokens_out,
        total_tokens=tokens_in + tokens_out,
        estimated_cost=round(cost, 6),
        by_source=build_groups(source_groups),
        by_model=build_groups(model_groups),
    )


def list_logs(
    db: Session,
    *,
    days: int = 30,
    source: str | None = None,
    status: Literal["success", "failure"] | None = None,
    operation: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> AiMonitoringLogsOut:
    conditions = _conditions(
        days=days,
        source=source,
        status=status,
        operation=operation,
    )
    total = db.scalar(select(func.count()).select_from(AiUsageLog).where(*conditions)) or 0
    rows = db.execute(
        select(AiUsageLog, User.email)
        .outerjoin(User, AiUsageLog.actor_user_id == User.id)
        .where(*conditions)
        .order_by(AiUsageLog.created_at.desc(), AiUsageLog.id.desc())
        .limit(limit)
        .offset(offset)
    ).all()

    items = [
        AiUsageLogOut(
            id=log.id,
            created_at=log.created_at,
            source=log.source,
            operation=log.operation,
            model_name=log.model_name,
            actor_email=email,
            success=log.success,
            tokens_in=log.tokens_in,
            tokens_out=log.tokens_out,
            estimated_cost=float(log.estimated_cost or 0),
            error_type=log.error_type,
        )
        for log, email in rows
    ]
    return AiMonitoringLogsOut(items=items, total=total, limit=limit, offset=offset)
