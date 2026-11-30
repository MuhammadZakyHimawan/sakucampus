from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Text,
    Uuid,
    desc,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class SecurityLog(Base):
    __tablename__ = "security_logs"
    __table_args__ = (
        CheckConstraint(
            "event IN ('login_success', 'login_failed', 'logout')",
            name="security_logs_event_check",
        ),
        CheckConstraint(
            "status IN ('success', 'failure')",
            name="security_logs_status_check",
        ),
        Index("security_logs_created_idx", desc("created_at")),
        Index("security_logs_event_created_idx", "event", desc("created_at")),
        Index("security_logs_status_created_idx", "status", desc("created_at")),
        Index("security_logs_actor_idx", "actor_user_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    event: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    actor_email: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_email: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    user_agent: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
