from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b9c1d2e3f4a5"
down_revision: str | Sequence[str] | None = "f3b8c1d2e4a7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "finance_settings",
        sa.Column("last_budget_rollover", sa.Date(), nullable=True),
    )

    op.create_table(
        "goal_withdrawals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("goal_id", sa.Uuid(), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column(
            "withdrawn_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("transaction_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("amount > 0", name="goal_withdrawals_amount_check"),
        sa.ForeignKeyConstraint(["goal_id"], ["goals.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["transaction_id"],
            ["transactions.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "goal_withdrawals_goal_date_idx",
        "goal_withdrawals",
        ["goal_id", sa.literal_column("withdrawn_at DESC")],
        unique=False,
    )
    op.create_index(
        "goal_withdrawals_transaction_id_idx",
        "goal_withdrawals",
        ["transaction_id"],
        unique=False,
    )

    op.drop_constraint("transactions_category_matches_type", "transactions", type_="check")
    op.create_check_constraint(
        "transactions_category_matches_type",
        "transactions",
        "(type = 'income' AND category IN "
        "('Uang Saku', 'Beasiswa', 'Gaji/Part-time', 'Hadiah', 'Lainnya')"
        ") OR (type = 'expense' AND length(trim(category)) > 0)"
        " OR (type = 'transfer' AND length(trim(category)) > 0)"
        " OR (type = 'savings' AND category = 'Tabungan')"
        " OR (type = 'savings_withdrawal' AND category = 'Tabungan')",
    )
    op.drop_constraint("transactions_type_check", "transactions", type_="check")
    op.create_check_constraint(
        "transactions_type_check",
        "transactions",
        "type IN ('income', 'expense', 'transfer', 'savings', 'savings_withdrawal')",
    )


def downgrade() -> None:
    op.drop_constraint("transactions_type_check", "transactions", type_="check")
    op.create_check_constraint(
        "transactions_type_check",
        "transactions",
        "type IN ('income', 'expense', 'transfer', 'savings')",
    )
    op.drop_constraint("transactions_category_matches_type", "transactions", type_="check")
    op.create_check_constraint(
        "transactions_category_matches_type",
        "transactions",
        "(type = 'income' AND category IN "
        "('Uang Saku', 'Beasiswa', 'Gaji/Part-time', 'Hadiah', 'Lainnya')"
        ") OR (type = 'expense' AND length(trim(category)) > 0)"
        " OR (type = 'transfer' AND length(trim(category)) > 0)"
        " OR (type = 'savings' AND category = 'Tabungan')",
    )

    op.drop_index("goal_withdrawals_transaction_id_idx", table_name="goal_withdrawals")
    op.drop_index("goal_withdrawals_goal_date_idx", table_name="goal_withdrawals")
    op.drop_table("goal_withdrawals")

    op.drop_column("finance_settings", "last_budget_rollover")
