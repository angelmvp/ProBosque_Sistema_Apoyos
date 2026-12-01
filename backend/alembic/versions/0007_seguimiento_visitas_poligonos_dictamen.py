"""HU-08 a HU-11: faltantes con plazo, notificaciones, visitas, polígonos y dictamen técnico.

Solo agrega tablas nuevas: no modifica datos existentes.
"""
from alembic import op
import sqlalchemy as sa

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

TIMESTAMP = sa.DateTime(timezone=True)


def upgrade() -> None:
    op.create_table(
        "dias_inhabiles",
        sa.Column("fecha", sa.Date, primary_key=True),
        sa.Column("descripcion", sa.String(160), nullable=False, server_default=""),
    )
    op.create_table(
        "requerimientos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, sa.ForeignKey("solicitudes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("faltantes", sa.JSON, nullable=False),
        sa.Column("mensaje", sa.Text, nullable=False, server_default=""),
        sa.Column("plazo_dias_habiles", sa.Integer, nullable=False),
        sa.Column("fecha_limite", sa.Date, nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="abierto"),
        sa.Column("creado_por_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("creado_en", TIMESTAMP, server_default=sa.func.now(), nullable=False),
        sa.Column("cerrado_en", TIMESTAMP, nullable=True),
    )
    op.create_index("ix_requerimientos_solicitud_id", "requerimientos", ["solicitud_id"])
    op.create_table(
        "notificaciones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, sa.ForeignKey("solicitudes.id", ondelete="CASCADE"), nullable=True),
        sa.Column("destinatario", sa.String(255), nullable=False),
        sa.Column("tipo", sa.String(40), nullable=False),
        sa.Column("asunto", sa.String(255), nullable=False),
        sa.Column("cuerpo", sa.Text, nullable=False),
        sa.Column("enviada", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("error", sa.Text, nullable=False, server_default=""),
        sa.Column("creada_en", TIMESTAMP, server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_notificaciones_solicitud_id", "notificaciones", ["solicitud_id"])
    op.create_table(
        "visitas",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, sa.ForeignKey("solicitudes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("fecha_programada", sa.Date, nullable=False),
        sa.Column("tecnico_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("programada_por_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="programada"),
        sa.Column("causa_no_realizada", sa.Text, nullable=False, server_default=""),
        sa.Column("diagnostico", sa.JSON, nullable=False),
        sa.Column("evidencias", sa.JSON, nullable=False),
        sa.Column("cerrada_en", TIMESTAMP, nullable=True),
        sa.Column("cerrada_por_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("creada_en", TIMESTAMP, server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_visitas_solicitud_id", "visitas", ["solicitud_id"])
    op.create_table(
        "poligonos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, sa.ForeignKey("solicitudes.id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("vertices", sa.JSON, nullable=False),
        sa.Column("superficie_calculada_ha", sa.Float, nullable=False),
        sa.Column("superficie_declarada_ha", sa.Float, nullable=True),
        sa.Column("diferencia_porcentaje", sa.Float, nullable=True),
        sa.Column("elegible", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("motivo", sa.Text, nullable=False, server_default=""),
        sa.Column("capturado_por_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("capturado_en", TIMESTAMP, server_default=sa.func.now(), nullable=False),
    )
    op.create_table(
        "dictamenes_tecnicos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, sa.ForeignKey("solicitudes.id", ondelete="CASCADE"),
                  nullable=False, unique=True),
        sa.Column("criterios", sa.JSON, nullable=False),
        sa.Column("resultado", sa.String(20), nullable=False, server_default=""),
        sa.Column("fundamento", sa.Text, nullable=False, server_default=""),
        sa.Column("observaciones", sa.Text, nullable=False, server_default=""),
        sa.Column("restriccion", sa.Text, nullable=False, server_default=""),
        sa.Column("estado", sa.String(20), nullable=False, server_default="borrador"),
        sa.Column("elaborado_por_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=False),
        sa.Column("emitido_en", TIMESTAMP, nullable=True),
        sa.Column("archivo_id", sa.Integer, sa.ForeignKey("archivos.id"), nullable=True),
        sa.Column("actualizado_en", TIMESTAMP, server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    for tabla in ("dictamenes_tecnicos", "poligonos", "visitas", "notificaciones",
                  "requerimientos", "dias_inhabiles"):
        op.drop_table(tabla)
