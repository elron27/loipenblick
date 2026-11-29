"""Parkinfo je Gebiet ohne festen Parkplatz (D26)

Revision ID: 0013
Revises: 0012
"""
from alembic import op
import sqlalchemy as sa

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("gebiete", sa.Column("parken_gebiet", sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column("gebiete", "parken_gebiet")
