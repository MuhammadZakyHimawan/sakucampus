from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f3b8c1d2e4a7"
down_revision: str | Sequence[str] | None = "c4d7e9b1a2f3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "ai_usage_logs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("operation", sa.Text(), nullable=False),
        sa.Column("model_name", sa.Text(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "success",
            sa.Boolean(),
            server_default=sa.text("true"),
            nullable=False,
        ),
        sa.Column(
            "tokens_in",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "tokens_out",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "estimated_cost",
            sa.Numeric(12, 6),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("error_type", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "source IN ('gemini', 'nlp_local')",
            name="ai_usage_logs_source_check",
        ),
        sa.CheckConstraint(
            "operation IN ('gemini_test', 'nlp_parse', 'nlp_fallback')",
            name="ai_usage_logs_operation_check",
        ),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ai_usage_logs_created_idx",
        "ai_usage_logs",
        [sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "ai_usage_logs_source_created_idx",
        "ai_usage_logs",
        ["source", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "ai_usage_logs_actor_idx",
        "ai_usage_logs",
        ["actor_user_id"],
        unique=False,
    )

    op.create_table(
        "security_logs",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("event", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("actor_email", sa.Text(), nullable=True),
        sa.Column("target_email", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.Text(), nullable=True),
        sa.Column("user_agent", sa.Text(), nullable=True),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "event IN ('login_success', 'login_failed', 'logout')",
            name="security_logs_event_check",
        ),
        sa.CheckConstraint(
            "status IN ('success', 'failure')",
            name="security_logs_status_check",
        ),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "security_logs_created_idx",
        "security_logs",
        [sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "security_logs_event_created_idx",
        "security_logs",
        ["event", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "security_logs_status_created_idx",
        "security_logs",
        ["status", sa.literal_column("created_at DESC")],
        unique=False,
    )
    op.create_index(
        "security_logs_actor_idx",
        "security_logs",
        ["actor_user_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("security_logs_actor_idx", table_name="security_logs")
    op.drop_index("security_logs_status_created_idx", table_name="security_logs")
    op.drop_index("security_logs_event_created_idx", table_name="security_logs")
    op.drop_index("security_logs_created_idx", table_name="security_logs")
    op.drop_table("security_logs")

    op.drop_index("ai_usage_logs_actor_idx", table_name="ai_usage_logs")
    op.drop_index("ai_usage_logs_source_created_idx", table_name="ai_usage_logs")
    op.drop_index("ai_usage_logs_created_idx", table_name="ai_usage_logs")
    op.drop_table("ai_usage_logs")
