"""Webcam-Befunde (Weissanteil mittags) als Indiz fuer fragliche Loipen (D19 AK 10)

Revision ID: 0015
Revises: 0014
"""
from alembic import op
import sqlalchemy as sa

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "webcam_befunde",
        sa.Column("url", sa.String(500), primary_key=True),
        sa.Column("gebiet_slug", sa.String(100), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("aufnahme_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("geprueft_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("befund", sa.String(20), nullable=False),
        sa.Column("weiss_anteil", sa.Float(), nullable=True),
    )
    op.create_index("ix_webcam_befunde_gebiet_slug", "webcam_befunde", ["gebiet_slug"])


def downgrade() -> None:
    op.drop_index("ix_webcam_befunde_gebiet_slug", "webcam_befunde")
    op.drop_table("webcam_befunde")
