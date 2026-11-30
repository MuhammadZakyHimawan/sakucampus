from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_admin_user
from app.database import get_db
from app.models import User
from app.schemas.admin_monitoring import (
    AiMonitoringLogsOut,
    AiMonitoringSummaryOut,
    GeminiTestRequest,
    GeminiTestResponse,
    SecurityLogsOut,
    SecuritySummaryOut,
)
from app.services import ai_monitoring_service, security_log_service
from app.services.gemini_service import GeminiServiceError, generate_content

router = APIRouter(prefix="/admin", tags=["admin-monitoring"])

DbSession = Annotated[Session, Depends(get_db)]
AdminUser = Annotated[User, Depends(get_admin_user)]


@router.get("/ai/monitoring/summary", response_model=AiMonitoringSummaryOut)
def get_ai_monitoring_summary(
    db: DbSession,
    _admin: AdminUser,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
    source: Literal["gemini", "nlp_local"] | None = None,
) -> AiMonitoringSummaryOut:
    return ai_monitoring_service.get_summary(db, days=days, source=source)


@router.get("/ai/monitoring/logs", response_model=AiMonitoringLogsOut)
def get_ai_monitoring_logs(
    db: DbSession,
    _admin: AdminUser,
    days: Annotated[int, Query(ge=1, le=365)] = 30,
    source: Literal["gemini", "nlp_local"] | None = None,
    status_filter: Literal["success", "failure"] | None = Query(None, alias="status"),
    operation: Literal["gemini_test", "nlp_parse", "nlp_fallback"] | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AiMonitoringLogsOut:
    return ai_monitoring_service.list_logs(
        db,
        days=days,
        source=source,
        status=status_filter,
        operation=operation,
        limit=limit,
        offset=offset,
    )


@router.post("/ai/gemini/test", response_model=GeminiTestResponse)
def test_gemini(
    payload: GeminiTestRequest,
    db: DbSession,
    admin: AdminUser,
) -> GeminiTestResponse:
    try:
        result = generate_content(payload.prompt)
    except GeminiServiceError as exc:
        ai_monitoring_service.record_usage(
            db,
            source="gemini",
            operation="gemini_test",
            model_name="unknown",
            actor_user_id=admin.id,
            success=False,
            error_type=exc.error_type,
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    cost = ai_monitoring_service.calculate_estimated_cost(
        result.tokens_in,
        result.tokens_out,
    )
    ai_monitoring_service.record_usage(
        db,
        source="gemini",
        operation="gemini_test",
        model_name=result.model,
        actor_user_id=admin.id,
        success=True,
        tokens_in=result.tokens_in,
        tokens_out=result.tokens_out,
        estimated_cost=cost,
    )
    return GeminiTestResponse(
        text=result.text,
        model=result.model,
        tokens_in=result.tokens_in,
        tokens_out=result.tokens_out,
        estimated_cost=cost,
    )


@router.get("/security/summary", response_model=SecuritySummaryOut)
def get_security_summary(
    db: DbSession,
    _admin: AdminUser,
    days: Annotated[int, Query(ge=1, le=365)] = 90,
) -> SecuritySummaryOut:
    return security_log_service.get_summary(db, days=days)


@router.get("/security/logs", response_model=SecurityLogsOut)
def get_security_logs(
    db: DbSession,
    _admin: AdminUser,
    days: Annotated[int, Query(ge=1, le=365)] = 90,
    event: Literal["login_success", "login_failed", "logout"] | None = None,
    status_filter: Literal["success", "failure"] | None = Query(None, alias="status"),
    search: str | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SecurityLogsOut:
    return security_log_service.list_logs(
        db,
        days=days,
        event=event,
        status=status_filter,
        search=search,
        limit=limit,
        offset=offset,
    )
