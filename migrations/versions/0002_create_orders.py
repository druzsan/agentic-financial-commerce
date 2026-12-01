"""Create the orders table.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.create_table(
        "orders",
        sa.Column("id", sa.String, primary_key=True),
        sa.Column("case_id", sa.String, nullable=False),
        sa.Column("mandate_id", sa.String, nullable=False),
        sa.Column("status", sa.String, nullable=False),
        sa.Column("document", JSONB, nullable=False),
    )
    op.create_index("ix_orders_case_id", "orders", ["case_id"])
    op.create_index("ix_orders_mandate_id", "orders", ["mandate_id"])


def downgrade() -> None:
    op.drop_table("orders")
