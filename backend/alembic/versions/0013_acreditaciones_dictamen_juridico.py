"""HU-12 (pedido del equipo): las 4 acreditaciones legales del mockup en el dictamen jurídico."""
from alembic import op
import sqlalchemy as sa

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None

CAMPOS = ("acredita_propiedad", "identidad_coincide", "representacion_acreditada", "sin_controversia")


def upgrade() -> None:
    for campo in CAMPOS:
        op.add_column("dictamenes_juridicos",
                      sa.Column(campo, sa.Boolean, nullable=False, server_default=sa.false()))


def downgrade() -> None:
    for campo in CAMPOS:
        op.drop_column("dictamenes_juridicos", campo)
