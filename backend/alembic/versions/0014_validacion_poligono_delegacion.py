"""HU-10.5 (corrección del profesor): la Delegación Regional valida el polígono antes del dictamen técnico.

Los polígonos de solicitudes que ya tienen dictamen técnico emitido se marcan como validados: pasaron
por el dictamen antes de que existiera este paso y no deben regresar.
"""
from alembic import op
import sqlalchemy as sa

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("poligonos", sa.Column("validacion", sa.String(20), nullable=False, server_default="pendiente"))
    op.add_column("poligonos", sa.Column("zona_correcta", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("poligonos", sa.Column("trazo_correcto", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("poligonos", sa.Column("observaciones_validacion", sa.Text, nullable=False, server_default=""))
    op.add_column("poligonos", sa.Column("validado_por_id", sa.Integer, sa.ForeignKey("usuarios.id"), nullable=True))
    op.add_column("poligonos", sa.Column("validado_en", sa.DateTime(timezone=True), nullable=True))
    op.execute("""
        UPDATE poligonos SET validacion = 'validado',
               observaciones_validacion = 'Dictaminado antes de la validación de la Delegación (HU-10.5).'
        WHERE solicitud_id IN (SELECT solicitud_id FROM dictamenes_tecnicos WHERE estado = 'emitido')
    """)


def downgrade() -> None:
    for columna in ("validado_en", "validado_por_id", "observaciones_validacion", "trazo_correcto",
                    "zona_correcta", "validacion"):
        op.drop_column("poligonos", columna)
