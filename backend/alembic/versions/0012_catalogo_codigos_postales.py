"""Catálogo de códigos postales (SEPOMEX) para domicilio y localidad del predio (correcciones HU-04/05)."""
import csv
import gzip
from pathlib import Path

from alembic import op
import sqlalchemy as sa

revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None

ARCHIVO = Path(__file__).resolve().parents[2] / "app" / "servicios" / "catalogo" / "datos" / "codigos_postales.tsv.gz"


def upgrade() -> None:
    tabla = op.create_table(
        "codigos_postales",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("codigo_postal", sa.String(5), nullable=False),
        sa.Column("asentamiento", sa.String(200), nullable=False),
        sa.Column("municipio", sa.String(120), nullable=False),
        sa.Column("estado", sa.String(60), nullable=False),
    )
    op.create_index("ix_codigos_postales_codigo_postal", "codigos_postales", ["codigo_postal"])
    with gzip.open(ARCHIVO, "rt", encoding="utf-8", newline="") as entrada:
        lote = []
        for fila in csv.DictReader(entrada, delimiter="\t"):
            lote.append(fila)
            if len(lote) == 5000:
                op.bulk_insert(tabla, lote)
                lote = []
        if lote:
            op.bulk_insert(tabla, lote)


def downgrade() -> None:
    op.drop_index("ix_codigos_postales_codigo_postal", table_name="codigos_postales")
    op.drop_table("codigos_postales")
