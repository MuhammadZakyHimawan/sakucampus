from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated, Literal

from pydantic import StringConstraints

from app.schemas.base import CamelModel

PromptText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=1000),
]

AiSource = Literal["gemini", "nlp_local"]
AiOperation = Literal["gemini_test", "nlp_parse", "nlp_fallback"]
SecurityEvent = Literal["login_success", "login_failed", "logout"]
SecurityStatus = Literal["success", "failure"]


class GeminiTestRequest(CamelModel):
    prompt: PromptText


class GeminiTestResponse(CamelModel):
    text: str
    model: str
    tokens_in: int
    tokens_out: int
    estimated_cost: float


class AiUsageLogOut(CamelModel):
    id: uuid.UUID
    created_at: datetime
    source: AiSource
    operation: AiOperation
    model_name: str
    actor_email: str | None = None
    success: bool
    tokens_in: int
    tokens_out: int
    estimated_cost: float
    error_type: str | None = None


class AiUsageGroupOut(CamelModel):
    key: str
    requests: int
    success_rate: float
    tokens: int
    estimated_cost: float


class AiMonitoringSummaryOut(CamelModel):
    total_requests: int
    successful_requests: int
    failed_requests: int
    success_rate: float
    total_tokens_in: int
    total_tokens_out: int
    total_tokens: int
    estimated_cost: float
    by_source: list[AiUsageGroupOut]
    by_model: list[AiUsageGroupOut]


class AiMonitoringLogsOut(CamelModel):
    items: list[AiUsageLogOut]
    total: int
    limit: int
    offset: int


class SecurityLogOut(CamelModel):
    id: uuid.UUID
    created_at: datetime
    event: SecurityEvent
    status: SecurityStatus
    actor_email: str | None = None
    target_email: str | None = None
    ip_address: str | None = None
    device: str | None = None
    failure_reason: str | None = None


class SecuritySummaryOut(CamelModel):
    total_events: int
    success_count: int
    failure_count: int
    failed_login_count: int


class SecurityLogsOut(CamelModel):
    items: list[SecurityLogOut]
    total: int
    limit: int
    offset: int
