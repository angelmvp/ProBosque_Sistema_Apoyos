"""Prefolio y folio por programa, revisión por documento, acuses de envío y expediente enlazado.

Migra los datos existentes del Sprint 2:
- Los folios globales de 5 dígitos conservan su valor; el esquema nuevo aplica de ahí en adelante.
- Las solicitudes existentes reciben un prefolio retroactivo.
"""
from alembic import op
import sqlalchemy as sa

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

CLAVES_CORTAS = {
    "capturando_carbono": "CC", "plantaciones_sustentables": "PS",
    "restauracion_hidrologico_forestal": "RHF", "servicios_ambientales_hidrologicos": "SAH",
    "manejo_forestal_sustentable": "MFS", "guardabosques": "PEG",
}
GRUPOS = (
    ("Mujeres / pueblos indígenas", False),
    ("Personas que se autoreconocen como afromexicanas", False),
    ("Personas con enfermedades crónico degenerativas", False),
    ("Víctimas u ofendidas en delitos con perspectiva de género", False),
    ("Personas repatriadas", False),
    ("Mujeres cuidadoras de hijas e hijos menores de mujeres privadas de la libertad", False),
    ("Ninguno", True),
)


def upgrade() -> None:
    conexion = op.get_bind()

    # Programas: clave corta
    op.add_column("programas", sa.Column("clave_corta", sa.String(10), nullable=True))
    for clave, corta in CLAVES_CORTAS.items():
        conexion.execute(sa.text("UPDATE programas SET clave_corta = :c WHERE clave = :k"),
                         {"c": corta, "k": clave})

    # Solicitudes: prefolio y convocatoria
    op.add_column("solicitudes", sa.Column("prefolio", sa.String(40), nullable=True))
    op.add_column("solicitudes", sa.Column("publicacion_id", sa.Integer(),
                                           sa.ForeignKey("publicaciones.id"), nullable=True))
    conexion.execute(sa.text("""
        UPDATE solicitudes s SET prefolio = x.valor
        FROM (
            SELECT s2.id,
                   'PRE-' || COALESCE(p.clave_corta, 'XX') || EXTRACT(YEAR FROM s2.creada_en)::int
                   || '-' || LPAD(ROW_NUMBER() OVER (
                        PARTITION BY s2.programa_id, EXTRACT(YEAR FROM s2.creada_en)
                        ORDER BY s2.id)::text, 2, '0') AS valor
            FROM solicitudes s2 JOIN programas p ON p.id = s2.programa_id
        ) x WHERE x.id = s.id
    """))
    op.create_unique_constraint("uq_solicitudes_prefolio", "solicitudes", ["prefolio"])

    # Contadores por programa, año y tipo (pre | folio)
    op.drop_table("contadores_folio")
    op.create_table(
        "contadores_folio",
        sa.Column("programa_id", sa.Integer(), sa.ForeignKey("programas.id"), primary_key=True),
        sa.Column("anio", sa.Integer(), primary_key=True),
        sa.Column("tipo", sa.String(10), primary_key=True),
        sa.Column("consecutivo", sa.Integer(), nullable=False, server_default="0"),
    )
    conexion.execute(sa.text("""
        INSERT INTO contadores_folio (programa_id, anio, tipo, consecutivo)
        SELECT programa_id, EXTRACT(YEAR FROM creada_en)::int, 'pre', COUNT(*)
        FROM solicitudes GROUP BY programa_id, EXTRACT(YEAR FROM creada_en)
    """))

    # Folios: unicidad por programa, año y consecutivo
    op.add_column("folios", sa.Column("programa_id", sa.Integer(), sa.ForeignKey("programas.id"),
                                      nullable=True))
    conexion.execute(sa.text(
        "UPDATE folios f SET programa_id = s.programa_id FROM solicitudes s WHERE s.id = f.solicitud_id"))
    op.drop_constraint("uq_folio_anio_consecutivo", "folios", type_="unique")
    op.create_unique_constraint("uq_folio_programa_anio_consecutivo", "folios",
                                ["programa_id", "anio", "consecutivo"])
    conexion.execute(sa.text("""
        INSERT INTO contadores_folio (programa_id, anio, tipo, consecutivo)
        SELECT programa_id, anio, 'folio', MAX(consecutivo) FROM folios
        WHERE programa_id IS NOT NULL GROUP BY programa_id, anio
    """))

    # Recepciones: se eliminan los tres checks globales
    for columna in ("solicitud_completa", "documentos_legibles", "corresponden_al_programa"):
        op.drop_column("recepciones", columna)

    # Documentos: revisión por documento
    op.add_column("documentos_solicitud", sa.Column("resultado", sa.String(20), nullable=True))
    op.add_column("documentos_solicitud", sa.Column("revisado_por_id", sa.Integer(),
                                                    sa.ForeignKey("usuarios.id"), nullable=True))
    op.add_column("documentos_solicitud", sa.Column("revisado_en", sa.DateTime(timezone=True),
                                                    nullable=True))

    # Acuses: de envío y de recepción
    op.add_column("acuses", sa.Column("tipo", sa.String(20), nullable=False,
                                      server_default="recepcion"))
    op.drop_constraint("acuses_solicitud_id_key", "acuses", type_="unique")
    op.create_unique_constraint("uq_acuse_solicitud_tipo", "acuses", ["solicitud_id", "tipo"])

    # Grupos prioritarios como registros independientes
    op.create_table(
        "grupos_prioritarios",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nombre", sa.String(255), nullable=False, unique=True),
        sa.Column("orden", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("peso", sa.Numeric(6, 2), nullable=True),
        sa.Column("excluyente", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "solicitud_grupos",
        sa.Column("solicitud_id", sa.Integer(),
                  sa.ForeignKey("solicitudes.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("grupo_id", sa.Integer(), sa.ForeignKey("grupos_prioritarios.id"), primary_key=True),
    )
    for orden, (nombre, excluyente) in enumerate(GRUPOS, 1):
        conexion.execute(sa.text(
            "INSERT INTO grupos_prioritarios (nombre, orden, excluyente) VALUES (:n, :o, :e)"),
            {"n": nombre, "o": orden, "e": excluyente})
    filas = conexion.execute(sa.text("SELECT id, datos_501 FROM solicitudes")).fetchall()
    ids_grupo = {n: i for i, n in conexion.execute(sa.text("SELECT id, nombre FROM grupos_prioritarios"))}
    for solicitud_id, datos in filas:
        grupos = (datos or {}).get("grupos") if isinstance(datos, dict) else None
        for nombre in grupos if isinstance(grupos, list) else []:
            if nombre in ids_grupo:
                conexion.execute(sa.text(
                    "INSERT INTO solicitud_grupos (solicitud_id, grupo_id) VALUES (:s, :g)"),
                    {"s": solicitud_id, "g": ids_grupo[nombre]})

    # Expedientes: enlazados a solicitud y convocatoria, con sus documentos
    op.add_column("expedientes", sa.Column("solicitud_id", sa.Integer(),
                                           sa.ForeignKey("solicitudes.id"), nullable=True))
    op.add_column("expedientes", sa.Column("publicacion_id", sa.Integer(),
                                           sa.ForeignKey("publicaciones.id"), nullable=True))
    op.add_column("expedientes", sa.Column("estado", sa.String(30), nullable=False,
                                           server_default="abierto"))
    op.create_unique_constraint("uq_expedientes_solicitud", "expedientes", ["solicitud_id"])
    conexion.execute(sa.text("""
        UPDATE expedientes e SET solicitud_id = f.solicitud_id
        FROM folios f WHERE f.valor = e.folio
    """))
    op.create_table(
        "expediente_documentos",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("expediente_id", sa.Integer(),
                  sa.ForeignKey("expedientes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("archivo_id", sa.Integer(), sa.ForeignKey("archivos.id"), nullable=False),
        sa.Column("origen", sa.String(20), nullable=False),
        sa.Column("tipo", sa.String(60), nullable=False),
        sa.Column("etiqueta", sa.String(255), nullable=False),
        sa.Column("agregado_en", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("expediente_id", "archivo_id", name="uq_expediente_archivo"),
    )
    conexion.execute(sa.text("""
        INSERT INTO expediente_documentos (expediente_id, archivo_id, origen, tipo, etiqueta)
        SELECT e.id, a.archivo_id, 'generado', 'acuse_recepcion', 'Acuse de recepción'
        FROM acuses a JOIN expedientes e ON e.solicitud_id = a.solicitud_id
    """))
    conexion.execute(sa.text("""
        INSERT INTO expediente_documentos (expediente_id, archivo_id, origen, tipo, etiqueta)
        SELECT e.id, d.archivo_id, 'presentado', r.clave, r.nombre
        FROM documentos_solicitud d
        JOIN expedientes e ON e.solicitud_id = d.solicitud_id
        JOIN requisitos r ON r.id = d.requisito_id
        WHERE d.archivo_id IS NOT NULL
        ON CONFLICT DO NOTHING
    """))


def downgrade() -> None:
    op.drop_table("expediente_documentos")
    op.drop_constraint("uq_expedientes_solicitud", "expedientes", type_="unique")
    op.drop_column("expedientes", "estado")
    op.drop_column("expedientes", "publicacion_id")
    op.drop_column("expedientes", "solicitud_id")
    op.drop_table("solicitud_grupos")
    op.drop_table("grupos_prioritarios")
    op.drop_constraint("uq_acuse_solicitud_tipo", "acuses", type_="unique")
    op.execute("DELETE FROM acuses WHERE tipo <> 'recepcion'")
    op.create_unique_constraint("acuses_solicitud_id_key", "acuses", ["solicitud_id"])
    op.drop_column("acuses", "tipo")
    op.drop_column("documentos_solicitud", "revisado_en")
    op.drop_column("documentos_solicitud", "revisado_por_id")
    op.drop_column("documentos_solicitud", "resultado")
    for columna in ("corresponden_al_programa", "documentos_legibles", "solicitud_completa"):
        op.add_column("recepciones", sa.Column(columna, sa.Boolean(), nullable=False,
                                               server_default=sa.false()))
    op.drop_constraint("uq_folio_programa_anio_consecutivo", "folios", type_="unique")
    op.create_unique_constraint("uq_folio_anio_consecutivo", "folios", ["anio", "consecutivo"])
    op.drop_column("folios", "programa_id")
    op.drop_table("contadores_folio")
    op.create_table(
        "contadores_folio",
        sa.Column("anio", sa.Integer(), primary_key=True),
        sa.Column("consecutivo", sa.Integer(), nullable=False, server_default="0"),
    )
    op.drop_constraint("uq_solicitudes_prefolio", "solicitudes", type_="unique")
    op.drop_column("solicitudes", "publicacion_id")
    op.drop_column("solicitudes", "prefolio")
    op.drop_column("programas", "clave_corta")
