"""Langlaeufer-Meldungen: Spur und Schnee als Mehrfachauswahl (M1 AK 7)

Revision ID: 0018
Revises: 0017
"""
from alembic import op
import sqlalchemy as sa

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("langlauf_meldungen") as b:
        b.alter_column("spur", existing_type=sa.String(12), type_=sa.String(40), existing_nullable=False)
        b.alter_column("schnee", existing_type=sa.String(12), type_=sa.String(64), existing_nullable=False)


def downgrade() -> None:
    # Mehrfachauswahl auf den ersten Wert kuerzen, sonst passt sie nicht in die alte Spaltenlaenge
    op.execute("UPDATE langlauf_meldungen SET spur = split_part(spur, ',', 1), schnee = split_part(schnee, ',', 1)")
    with op.batch_alter_table("langlauf_meldungen") as b:
        b.alter_column("spur", existing_type=sa.String(40), type_=sa.String(12), existing_nullable=False)
        b.alter_column("schnee", existing_type=sa.String(64), type_=sa.String(12), existing_nullable=False)
