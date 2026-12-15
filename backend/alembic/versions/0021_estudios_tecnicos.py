"""Estudio técnico por tercero de RHF, revisado por el técnico (borrador, 2026-12-14)."""
import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "estudios_tecnicos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, sa.ForeignKey("solicitudes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("archivo_id", sa.Integer, sa.ForeignKey("archivos.id"), nullable=False),
        sa.Column("responsable", sa.String(200), nullable=False),
        sa.Column("fecha_estudio", sa.Date, nullable=False),
        sa.Column("resumen", sa.Text, nullable=False, server_default=""),
        sa.Column("estado", sa.String(20), nullable=False, server_default="pendiente"),
        sa.Column("observaciones_tecnico", sa.Text, nullable=False, server_default=""),
        sa.Column("subido_por_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("revisado_por_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("revisado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_estudios_tecnicos_solicitud_id", "estudios_tecnicos", ["solicitud_id"])


def downgrade() -> None:
    op.drop_table("estudios_tecnicos")
