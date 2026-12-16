"""Add daily reading-time history copied from frontend Application Insights.

POSTGRES_API_RUNTIME_ROLE can explicitly grant API DML when the deployment
does not use default ACLs. Downgrade discards the copied history.
"""

import os
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0065_add_daily_page_reads"
down_revision: str | None = "0064_add_daily_page_views"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.execute("SET LOCAL statement_timeout = '2min'")
    op.create_table(
        "daily_page_reads",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("page", sa.Text(), nullable=False),
        sa.Column("reads", sa.BigInteger(), nullable=False),
        sa.Column("finished_reads", sa.BigInteger(), nullable=False),
        sa.Column("active_seconds", sa.BigInteger(), nullable=False),
        sa.Column("median_active_seconds", sa.BigInteger(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "reads >= 0 AND finished_reads BETWEEN 0 AND reads "
            "AND active_seconds >= 0 AND median_active_seconds >= 0",
            name="ck_daily_page_reads_counts",
        ),
        sa.PrimaryKeyConstraint("day", "page"),
    )
    role = os.environ.get("POSTGRES_API_RUNTIME_ROLE")
    if role:
        if not role.replace("_", "").isalnum() or len(role) > 63:
            raise ValueError("POSTGRES_API_RUNTIME_ROLE must be a valid identifier.")
        op.execute(
            f'GRANT SELECT, INSERT, UPDATE, DELETE ON daily_page_reads TO "{role}"'
        )


def downgrade() -> None:
    op.execute("SET LOCAL lock_timeout = '5s'")
    op.execute("SET LOCAL statement_timeout = '2min'")
    op.drop_table("daily_page_reads")
