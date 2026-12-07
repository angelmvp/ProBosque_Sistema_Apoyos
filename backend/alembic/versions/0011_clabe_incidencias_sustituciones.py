"""3 programas completos, entrega 2: CLABE (HU-19), incidencias (HU-25) y sustituciones (HU-35)."""
from alembic import op
import sqlalchemy as sa

revision = "0011"
down_revision = "0010"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)
DINERO = sa.Numeric(14, 2)


def _fk(destino: str, **kw):
    return sa.ForeignKey(destino, **kw)


def upgrade() -> None:
    op.create_table(
        "cuentas_bancarias",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("titular", sa.String(200), nullable=False),
        sa.Column("banco", sa.String(120), nullable=False),
        sa.Column("clabe", sa.String(18), nullable=False),
        sa.Column("caratula_archivo_id", sa.Integer, _fk("archivos.id"), nullable=True),
        sa.Column("registrada_en", TS, nullable=False, server_default=sa.func.now()),
        sa.Column("actualizada_en", TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "incidencias",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("causa", sa.String(40), nullable=False),
        sa.Column("fecha_deteccion", sa.Date, nullable=False),
        sa.Column("descripcion", sa.Text, nullable=False),
        sa.Column("accion", sa.String(20), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="vigente"),
        sa.Column("estado_previo", sa.String(30), nullable=False),
        sa.Column("evidencias", sa.JSON, nullable=False),
        sa.Column("registrada_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("registrada_en", TS, nullable=False, server_default=sa.func.now()),
        sa.Column("motivo_levantamiento", sa.Text, nullable=False, server_default=""),
        sa.Column("levantada_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("levantada_en", TS, nullable=True),
    )
    op.create_table(
        "sustituciones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("baja_solicitud_id", sa.Integer, _fk("solicitudes.id"), nullable=False, unique=True),
        sa.Column("sustituta_solicitud_id", sa.Integer, _fk("solicitudes.id"), nullable=False, unique=True),
        sa.Column("monto_liberado", DINERO, nullable=False),
        sa.Column("monto_aprobado", DINERO, nullable=False),
        sa.Column("motivo", sa.Text, nullable=False, server_default=""),
        sa.Column("omitidas", sa.JSON, nullable=False),
        sa.Column("aplicada_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("aplicada_en", TS, nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    for tabla in ("sustituciones", "incidencias", "cuentas_bancarias"):
        op.drop_table(tabla)
