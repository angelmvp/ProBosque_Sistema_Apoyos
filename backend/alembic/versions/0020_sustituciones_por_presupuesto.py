"""HU-35: una baja puede sustituirse con varias candidatas mientras alcance el presupuesto (2026-12-14)."""
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE sustituciones DROP CONSTRAINT IF EXISTS sustituciones_baja_solicitud_id_key")
    op.create_index("ix_sustituciones_baja_solicitud_id", "sustituciones", ["baja_solicitud_id"])


def downgrade() -> None:
    op.drop_index("ix_sustituciones_baja_solicitud_id", table_name="sustituciones")
    op.create_unique_constraint("sustituciones_baja_solicitud_id_key", "sustituciones", ["baja_solicitud_id"])
