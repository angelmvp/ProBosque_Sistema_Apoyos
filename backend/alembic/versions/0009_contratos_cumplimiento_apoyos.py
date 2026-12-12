"""3 programas completos, parte 1: contratos (HU-17, HU-18), apoyos (HU-22) e informe y verificación (HU-20, HU-21)."""
from alembic import op
import sqlalchemy as sa

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

TS = sa.DateTime(timezone=True)
DINERO = sa.Numeric(14, 2)


def _fk(destino: str, **kw):
    return sa.ForeignKey(destino, **kw)


def upgrade() -> None:
    op.create_table(
        "contratos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("tipo", sa.String(20), nullable=False, server_default="contrato"),
        sa.Column("estado", sa.String(20), nullable=False, server_default="borrador"),
        sa.Column("superficie_ha", sa.Numeric(12, 4), nullable=False, server_default="0"),
        sa.Column("actividades", sa.Text, nullable=False, server_default=""),
        sa.Column("monto_total", DINERO, nullable=False, server_default="0"),
        sa.Column("observaciones_juridico", sa.Text, nullable=False, server_default=""),
        sa.Column("elaborado_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("liberado_en", TS, nullable=True),
        sa.Column("fecha_limite_firma", sa.Date, nullable=True),
        sa.Column("archivo_id", sa.Integer, _fk("archivos.id"), nullable=True),
        sa.Column("archivo_firmado_id", sa.Integer, _fk("archivos.id"), nullable=True),
        sa.Column("motivo_rechazo_firma", sa.Text, nullable=False, server_default=""),
        sa.Column("firmado_en", TS, nullable=True),
        sa.Column("fecha_fin", sa.Date, nullable=True),
        sa.Column("creado_en", TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "calculos_apoyo",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("superficie_considerada_ha", sa.Numeric(12, 4), nullable=False),
        sa.Column("tope_aplicado", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("monto_total", DINERO, nullable=False),
        sa.Column("calculado_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("calculado_en", TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "ministraciones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("calculo_id", sa.Integer, _fk("calculos_apoyo.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("numero", sa.Integer, nullable=False),
        sa.Column("porcentaje", sa.Numeric(5, 2), nullable=False),
        sa.Column("monto", DINERO, nullable=False),
        sa.Column("condicion", sa.String(20), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="programada"),
    )
    op.create_table(
        "informes_finales",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("archivo_id", sa.Integer, _fk("archivos.id"), nullable=False),
        sa.Column("evidencias", sa.JSON, nullable=False),
        sa.Column("entregado_en", TS, nullable=False, server_default=sa.func.now()),
        sa.Column("extemporaneo", sa.Boolean, nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "verificaciones_cumplimiento",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("porcentaje_cumplimiento", sa.Numeric(5, 2), nullable=False),
        sa.Column("minimo_requerido", sa.Numeric(5, 2), nullable=False),
        sa.Column("observaciones", sa.Text, nullable=False, server_default=""),
        sa.Column("evidencias", sa.JSON, nullable=False),
        sa.Column("cumple", sa.Boolean, nullable=False),
        sa.Column("minuta_archivo_id", sa.Integer, _fk("archivos.id"), nullable=True),
        sa.Column("pago_solicitado_en", TS, nullable=True),
        sa.Column("verificada_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("verificada_en", TS, nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    for tabla in ("verificaciones_cumplimiento", "informes_finales", "ministraciones", "calculos_apoyo", "contratos"):
        op.drop_table(tabla)
