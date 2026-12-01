"""Create the prices table.

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def upgrade() -> None:
    op.create_table(
        "prices",
        sa.Column("isin", sa.String, primary_key=True),
        sa.Column("day", sa.Date, primary_key=True),
        sa.Column("price", sa.Numeric(18, 4), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("prices")
