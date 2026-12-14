"""HU-21 en dos etapas: visita del técnico de campo (2026-12-13)."""
from alembic import op
import sqlalchemy as sa

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "visitas_cumplimiento",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, sa.ForeignKey("solicitudes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("porcentaje_cumplimiento", sa.Numeric(5, 2), nullable=False),
        sa.Column("observaciones", sa.Text, nullable=False, server_default=""),
        sa.Column("evidencias", sa.JSON, nullable=False),
        sa.Column("acuse_archivo_id", sa.Integer, sa.ForeignKey("archivos.id"), nullable=True),
        sa.Column("tecnico_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("visitada_en", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_visitas_cumplimiento_solicitud_id", "visitas_cumplimiento", ["solicitud_id"])


def downgrade() -> None:
    op.drop_index("ix_visitas_cumplimiento_solicitud_id", table_name="visitas_cumplimiento")
    op.drop_table("visitas_cumplimiento")
