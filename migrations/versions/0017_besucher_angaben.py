"""Bestaetigte Angaben von Besuchern zu Datenluecken (M14)

Revision ID: 0017
Revises: 0016
"""
from alembic import op
import sqlalchemy as sa

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "besucher_angaben",
        sa.Column("id", sa.String(16), primary_key=True),
        sa.Column("ziel", sa.String(40), nullable=False),
        sa.Column("gebiet", sa.String(80), nullable=False, index=True),
        sa.Column("feld", sa.String(20), nullable=False),
        sa.Column("ort", sa.String(24), nullable=False),
        sa.Column("wert", sa.String(12), nullable=False),
        sa.Column("bestaetigt_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("besucher_angaben")
