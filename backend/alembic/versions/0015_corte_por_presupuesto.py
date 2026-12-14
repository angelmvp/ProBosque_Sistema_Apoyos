"""Corte del comité solo por presupuesto (2026-12-13): se elimina el máximo de cupos y el comité puede autorizar
un monto distinto al presupuesto publicado (el original no se sobrescribe)."""
from alembic import op
import sqlalchemy as sa

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("publicaciones", "cupos_maximos")
    op.drop_column("priorizaciones", "cupos_maximos")
    op.add_column("priorizaciones", sa.Column("monto_autorizado", sa.Numeric(14, 2), nullable=True))
    op.add_column("priorizaciones", sa.Column("monto_autorizado_por_id", sa.Integer,
                                              sa.ForeignKey("usuarios.id"), nullable=True))
    op.add_column("priorizaciones", sa.Column("monto_autorizado_en", sa.DateTime(timezone=True), nullable=True))
    # Lo que se propuso por «cupo agotado» ya no existe como motivo: queda como presupuesto insuficiente.
    op.execute("UPDATE priorizacion_items SET motivo = 'presupuesto_insuficiente' WHERE motivo = 'cupo_agotado'")


def downgrade() -> None:
    op.drop_column("priorizaciones", "monto_autorizado_en")
    op.drop_column("priorizaciones", "monto_autorizado_por_id")
    op.drop_column("priorizaciones", "monto_autorizado")
    op.add_column("priorizaciones", sa.Column("cupos_maximos", sa.Integer, nullable=False, server_default="3"))
    op.add_column("publicaciones", sa.Column("cupos_maximos", sa.Integer, nullable=True))
