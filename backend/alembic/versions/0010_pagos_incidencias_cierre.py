"""3 programas completos, parte 2: solicitudes de pago y pagos (HU-23, HU-24) y cierre de la convocatoria (HU-26).

Las incidencias (HU-25) y las sustituciones (HU-35) se agregan en la segunda entrega.
"""
from alembic import op
import sqlalchemy as sa

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)


def _fk(destino: str, **kw):
    return sa.ForeignKey(destino, **kw)


def upgrade() -> None:
    op.create_table(
        "solicitudes_pago",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("ministracion_id", sa.Integer, _fk("ministraciones.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="solicitada"),
        sa.Column("solicitada_en", TS, nullable=False, server_default=sa.func.now()),
        sa.Column("solicitada_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("fecha_limite_pago", sa.Date, nullable=False),
        sa.Column("oficio_archivo_id", sa.Integer, _fk("archivos.id"), nullable=True),
        sa.Column("soporte", sa.Text, nullable=False, server_default=""),
    )
    op.create_table(
        "pagos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_pago_id", sa.Integer, _fk("solicitudes_pago.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("fecha", sa.Date, nullable=False),
        sa.Column("monto", sa.Numeric(14, 2), nullable=False),
        sa.Column("medio", sa.String(20), nullable=False),
        sa.Column("referencia", sa.String(120), nullable=False, server_default=""),
        sa.Column("con_retraso", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("registrado_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("registrado_en", TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "cierres_convocatoria",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("publicacion_id", sa.Integer, _fk("publicaciones.id"), nullable=False, unique=True),
        sa.Column("resumen", sa.JSON, nullable=False),
        sa.Column("cerrado_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("cerrado_en", TS, nullable=False),
        sa.Column("archivo_id", sa.Integer, _fk("archivos.id"), nullable=True),
    )


def downgrade() -> None:
    for tabla in ("cierres_convocatoria", "pagos", "solicitudes_pago"):
        op.drop_table(tabla)
