"""Nómina por lote y confirmación de recepción del pago (2026-12-13)."""
from alembic import op
import sqlalchemy as sa

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("pagos", sa.Column("recepcion_confirmada_en", sa.DateTime(timezone=True), nullable=True))
    op.add_column("pagos", sa.Column("lote", sa.String(40), nullable=False, server_default=""))


def downgrade() -> None:
    op.drop_column("pagos", "lote")
    op.drop_column("pagos", "recepcion_confirmada_en")
