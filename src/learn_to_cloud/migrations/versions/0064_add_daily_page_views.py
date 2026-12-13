"""Add daily page-view history copied from frontend Application Insights.

POSTGRES_API_RUNTIME_ROLE can explicitly grant API DML when the deployment
does not use default ACLs. Downgrade discards the copied history.
"""

import os
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0064_add_daily_page_views"
down_revision: str | None = "0063_drop_orphan_typed_value_function"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.execute("SET LOCAL statement_timeout = '2min'")
    op.create_table(
        "daily_page_views",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("dimension", sa.Text(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("page_views", sa.BigInteger(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "dimension IN ('total', 'page', 'country', 'referrer')",
            name="ck_daily_page_views_dimension",
        ),
        sa.CheckConstraint(
            "dimension <> 'total' OR value = ''",
            name="ck_daily_page_views_total_value",
        ),
        sa.CheckConstraint("page_views >= 0", name="ck_daily_page_views_nonnegative"),
        sa.PrimaryKeyConstraint("day", "dimension", "value"),
    )
    role = os.environ.get("POSTGRES_API_RUNTIME_ROLE")
    if role:
        if not role.replace("_", "").isalnum() or len(role) > 63:
            raise ValueError("POSTGRES_API_RUNTIME_ROLE must be a valid identifier.")
        op.execute(
            f'GRANT SELECT, INSERT, UPDATE, DELETE ON daily_page_views TO "{role}"'
        )


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.execute("SET LOCAL statement_timeout = '2min'")
    op.drop_table("daily_page_views")
