"""Registros previos para validar el número de refrendo (2026-12-13)."""
from alembic import op
import sqlalchemy as sa

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "registros_refrendo",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("anio", sa.Integer, nullable=False),
        sa.Column("folio", sa.String(40), nullable=False),
        sa.Column("curp", sa.String(18), nullable=False),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("programa_clave", sa.String(60), nullable=False),
        sa.Column("predio", sa.String(200), nullable=False, server_default=""),
        sa.Column("superficie_ha", sa.Numeric(10, 3), nullable=True),
        sa.Column("municipio", sa.String(120), nullable=False, server_default=""),
        sa.UniqueConstraint("anio", "folio", name="uq_registro_refrendo_anio_folio"),
    )


def downgrade() -> None:
    op.drop_table("registros_refrendo")
