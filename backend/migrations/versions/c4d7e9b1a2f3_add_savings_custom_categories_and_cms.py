from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c4d7e9b1a2f3"
down_revision: str | Sequence[str] | None = "a7e4c19b2d30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "expense_categories",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(name)) BETWEEN 1 AND 100", name="expense_categories_name_check"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "name", name="expense_categories_user_name_key"),
    )
    op.create_index("expense_categories_user_name_idx", "expense_categories", ["user_id", "name"])

    op.create_table(
        "education_articles",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("author_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("link_url", sa.Text(), nullable=False),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("tags", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column(
            "is_published",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "length(trim(title)) BETWEEN 1 AND 200", name="education_articles_title_check"
        ),
        sa.CheckConstraint(
            "length(trim(link_url)) BETWEEN 1 AND 2000", name="education_articles_link_check"
        ),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "education_articles_published_created_idx",
        "education_articles",
        ["is_published", sa.literal_column("created_at DESC")],
        unique=False,
    )

    op.add_column("goal_contributions", sa.Column("transaction_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "goal_contributions_transaction_id_fkey",
        "goal_contributions",
        "transactions",
        ["transaction_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        "goal_contributions_transaction_id_idx",
        "goal_contributions",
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
        " OR (type = 'savings' AND category = 'Tabungan')",
    )
    op.drop_constraint("transactions_type_check", "transactions", type_="check")
    op.create_check_constraint(
        "transactions_type_check",
        "transactions",
        "type IN ('income', 'expense', 'transfer', 'savings')",
    )

    op.drop_constraint("budgets_category_check", "budgets", type_="check")
    op.create_check_constraint(
        "budgets_category_check",
        "budgets",
        "length(trim(category)) > 0",
    )


def downgrade() -> None:
    op.drop_constraint("budgets_category_check", "budgets", type_="check")
    op.create_check_constraint(
        "budgets_category_check",
        "budgets",
        "category IN ("
        "'Kebutuhan Primer', 'Gaya Hidup', 'Pendidikan', 'Transportasi', "
        "'Kesehatan', 'Tagihan', 'Lainnya'"
        ")",
    )

    op.drop_constraint("transactions_type_check", "transactions", type_="check")
    op.create_check_constraint(
        "transactions_type_check",
        "transactions",
        "type IN ('income', 'expense', 'transfer')",
    )
    op.drop_constraint("transactions_category_matches_type", "transactions", type_="check")
    op.create_check_constraint(
        "transactions_category_matches_type",
        "transactions",
        "(type = 'expense' AND category IN ("
        "'Kebutuhan Primer', 'Gaya Hidup', 'Pendidikan', 'Transportasi', "
        "'Kesehatan', 'Tagihan', 'Lainnya'"
        ") OR type = 'income' AND category IN ("
        "'Uang Saku', 'Beasiswa', 'Gaji/Part-time', 'Hadiah', 'Lainnya'"
        ") OR type = 'transfer' AND category = 'Lainnya')",
    )

    op.drop_index("goal_contributions_transaction_id_idx", table_name="goal_contributions")
    op.drop_constraint(
        "goal_contributions_transaction_id_fkey",
        "goal_contributions",
        type_="foreignkey",
    )
    op.drop_column("goal_contributions", "transaction_id")

    op.drop_index("education_articles_published_created_idx", table_name="education_articles")
    op.drop_table("education_articles")

    op.drop_index("expense_categories_user_name_idx", table_name="expense_categories")
    op.drop_table("expense_categories")
