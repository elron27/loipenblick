"""Langlaeufer-Meldungen, nur feste Felder ohne Freitext (M8, E-46)

Revision ID: 0014
Revises: 0013
"""
from alembic import op
import sqlalchemy as sa

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "langlauf_meldungen",
        sa.Column("id", sa.String(16), primary_key=True),
        sa.Column("ziel", sa.String(40), nullable=False),
        sa.Column("gebiet", sa.String(80), nullable=False),
        sa.Column("zeit", sa.DateTime(timezone=True), nullable=False),
        sa.Column("wann", sa.String(12), nullable=False),
        sa.Column("spur", sa.String(12), nullable=False),
        sa.Column("schnee", sa.String(12), nullable=False),
        sa.Column("mit_text", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("entfernt", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_langlauf_meldungen_gebiet", "langlauf_meldungen", ["gebiet"])
    op.create_index("ix_langlauf_meldungen_zeit", "langlauf_meldungen", ["zeit"])


def downgrade() -> None:
    op.drop_index("ix_langlauf_meldungen_zeit", "langlauf_meldungen")
    op.drop_index("ix_langlauf_meldungen_gebiet", "langlauf_meldungen")
    op.drop_table("langlauf_meldungen")
