"""telegram webhook idempotency and persistent pending confirmations

Revision ID: c4d8e7a1f9b2
Revises: a7e4c19b2d30
Create Date: 2026-11-29 00:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c4d8e7a1f9b2"
down_revision: str | Sequence[str] | None = "a7e4c19b2d30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "telegram_processed_updates",
        sa.Column("update_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("update_id", name="telegram_processed_updates_pkey"),
    )
    op.create_table(
        "telegram_pending_confirmations",
        sa.Column("telegram_user_id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("parsed_json", sa.Text(), nullable=False),
        sa.Column("verification_json", sa.Text(), nullable=False),
        sa.Column("verification_model", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("telegram_user_id", name="telegram_pending_confirmations_pkey"),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("telegram_pending_confirmations")
    op.drop_table("telegram_processed_updates")
