from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    Uuid,
    desc,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AiUsageLog(Base):
    __tablename__ = "ai_usage_logs"
    __table_args__ = (
        CheckConstraint(
            "source IN ('gemini', 'nlp_local')",
            name="ai_usage_logs_source_check",
        ),
        CheckConstraint(
            "operation IN ('gemini_test', 'nlp_parse', 'nlp_fallback')",
            name="ai_usage_logs_operation_check",
        ),
        Index("ai_usage_logs_created_idx", desc("created_at")),
        Index("ai_usage_logs_source_created_idx", "source", desc("created_at")),
        Index("ai_usage_logs_actor_idx", "actor_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    source: Mapped[str] = mapped_column(Text, nullable=False)
    operation: Mapped[str] = mapped_column(Text, nullable=False)
    model_name: Mapped[str] = mapped_column(Text, nullable=False)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    success: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    tokens_in: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    tokens_out: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    estimated_cost: Mapped[float] = mapped_column(
        Numeric(12, 6),
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    error_type: Mapped[str | None] = mapped_column(Text, nullable=True)
