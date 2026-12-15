"""Firma del contrato con botón: fecha y hora de la firma aplicada por el sistema (2026-12-13)."""
from alembic import op
import sqlalchemy as sa

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("contratos", sa.Column("firma_aplicada_en", sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    op.drop_column("contratos", "firma_aplicada_en")
