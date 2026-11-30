from __future__ import annotations

from typing import Annotated, cast

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.categories import ExpenseCategory, IncomeCategory, TransactionType
from app.core.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.modules.nlp.service import (
    CONFIDENCE_CONFIRMATION_THRESHOLD,
    load_nlp_metrics,
    parse_transaction_text,
)
from app.schemas.nlp import NlpMetricsResponse, NlpParseRequest, NlpParseResponse
from app.services import ai_monitoring_service
from app.services.gemini_service import GeminiServiceError, classify_transaction_text

router = APIRouter(prefix="/nlp", tags=["nlp"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentUser = Annotated[User, Depends(get_current_user)]


@router.post("/parse", response_model=NlpParseResponse)
def parse_text(
    payload: NlpParseRequest,
    current_user: CurrentUser,
    db: DbSession,
) -> NlpParseResponse:
    settings = get_settings()
    parsed = parse_transaction_text(payload.text)

    ai_monitoring_service.record_usage(
        db,
        source="nlp_local",
        operation="nlp_parse",
        model_name=parsed.model_name,
        actor_user_id=current_user.id,
        success=True,
        estimated_cost=0,
    )

    response_type: TransactionType = parsed.type
    response_category: ExpenseCategory | IncomeCategory = parsed.category
    confidence = parsed.confidence
    model_name = parsed.model_name
    needs_confirmation = parsed.needs_confirmation

    should_fallback = (
        bool(settings.gemini_api_key)
        and parsed.confidence < settings.nlp_gemini_fallback_confidence
    )

    if should_fallback:
        try:
            classified = classify_transaction_text(payload.text)
        except GeminiServiceError as exc:
            ai_monitoring_service.record_usage(
                db,
                source="gemini",
                operation="nlp_fallback",
                model_name=settings.gemini_model,
                actor_user_id=current_user.id,
                success=False,
                error_type=exc.error_type,
            )
        else:
            ai_monitoring_service.record_usage(
                db,
                source="gemini",
                operation="nlp_fallback",
                model_name=classified.model,
                actor_user_id=current_user.id,
                success=True,
                tokens_in=classified.tokens_in,
                tokens_out=classified.tokens_out,
            )
            response_type = cast(TransactionType, classified.type)
            response_category = cast(ExpenseCategory | IncomeCategory, classified.category)
            confidence = classified.confidence
            model_name = classified.model
            needs_confirmation = (
                parsed.amount is None or confidence < CONFIDENCE_CONFIRMATION_THRESHOLD
            )

    return NlpParseResponse(
        raw_text=parsed.raw_text,
        amount=parsed.amount,
        type=response_type,
        category=response_category,
        description=parsed.description,
        confidence=confidence,
        needs_confirmation=needs_confirmation,
        model_name=model_name,
        date=parsed.date,
    )


@router.get("/metrics", response_model=NlpMetricsResponse)
def get_metrics(_current_user: CurrentUser) -> NlpMetricsResponse:
    metrics = load_nlp_metrics()
    if metrics is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact metrik NLP belum tersedia. Jalankan skrip training terlebih dahulu.",
        )
    return NlpMetricsResponse.model_validate(metrics)
