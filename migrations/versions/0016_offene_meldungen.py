"""Offene Meldungen: erkannte Ereignisse ueberstehen einen Abbruch vor dem Versand (B2)

Revision ID: 0016
Revises: 0015
"""
from alembic import op
import sqlalchemy as sa

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "offene_meldungen",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("art", sa.String(16), nullable=False),
        sa.Column("daten", sa.JSON(), nullable=False),
        sa.Column("erkannt_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("offene_meldungen")
