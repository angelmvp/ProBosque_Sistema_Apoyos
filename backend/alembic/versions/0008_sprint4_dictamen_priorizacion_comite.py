"""Sprint 4 (HU-12 a HU-16): dictamen jurídico, puntaje, priorización, comité y resultados.

Parte A (punto a del plan): separa el grupo prioritario «Mujeres / pueblos indígenas» en «Mujeres» y
«Pueblos y comunidades indígenas». Solo afecta datos de desarrollo.
Parte B: columnas de presupuesto/cupos/tarifa y monto solicitado, y las tablas de HU-12 a HU-16.
"""
import json

from alembic import op
import sqlalchemy as sa

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

VIEJO = "Mujeres / pueblos indígenas"
NUEVOS = ("Mujeres", "Pueblos y comunidades indígenas")


def _separar_grupo() -> None:
    con = op.get_bind()
    viejo = con.execute(sa.text("SELECT id, orden FROM grupos_prioritarios WHERE nombre = :n"),
                        {"n": VIEJO}).first()
    if viejo is None:
        return
    # Hace lugar para el segundo grupo conservando el orden de los demás.
    con.execute(sa.text("UPDATE grupos_prioritarios SET orden = orden + 1 WHERE orden > :o"), {"o": viejo.orden})
    ids = []
    for desplazamiento, nombre in enumerate(NUEVOS):
        existente = con.execute(sa.text("SELECT id FROM grupos_prioritarios WHERE nombre = :n"),
                                {"n": nombre}).scalar()
        if existente is None:
            existente = con.execute(sa.text(
                "INSERT INTO grupos_prioritarios (nombre, orden, excluyente) VALUES (:n, :o, false) RETURNING id"),
                {"n": nombre, "o": viejo.orden + desplazamiento}).scalar()
        ids.append(existente)
    # No hay forma de saber cuál era: el vínculo viejo pasa a ambos grupos.
    for solicitud_id in con.execute(sa.text("SELECT solicitud_id FROM solicitud_grupos WHERE grupo_id = :g"),
                                    {"g": viejo.id}).scalars().all():
        for nuevo in ids:
            con.execute(sa.text(
                "INSERT INTO solicitud_grupos (solicitud_id, grupo_id) VALUES (:s, :g) ON CONFLICT DO NOTHING"),
                {"s": solicitud_id, "g": nuevo})
    con.execute(sa.text("DELETE FROM solicitud_grupos WHERE grupo_id = :g"), {"g": viejo.id})
    con.execute(sa.text("DELETE FROM grupos_prioritarios WHERE id = :g"), {"g": viejo.id})
    # Nombres dentro de solicitudes.datos_501["grupos"].
    for fila in con.execute(sa.text("SELECT id, datos_501 FROM solicitudes")).all():
        datos = fila.datos_501
        grupos = datos.get("grupos") if isinstance(datos, dict) else None
        if not isinstance(grupos, list) or VIEJO not in grupos:
            continue
        nuevos = []
        for g in grupos:
            for n in (NUEVOS if g == VIEJO else (g,)):
                if n not in nuevos:
                    nuevos.append(n)
        con.execute(sa.text("UPDATE solicitudes SET datos_501 = CAST(:d AS json) WHERE id = :i"),
                    {"d": json.dumps({**datos, "grupos": nuevos}, ensure_ascii=False), "i": fila.id})


TS = sa.DateTime(timezone=True)
DINERO = sa.Numeric(14, 2)


def _fk(destino: str, **kw):
    return sa.ForeignKey(destino, **kw)


def upgrade() -> None:
    _separar_grupo()
    op.add_column("publicaciones", sa.Column("presupuesto_total", DINERO, nullable=True))
    op.add_column("publicaciones", sa.Column("cupos_maximos", sa.Integer, nullable=True))
    op.add_column("publicaciones", sa.Column("tarifa_por_ha", DINERO, nullable=True))
    op.add_column("solicitudes", sa.Column("monto_solicitado", DINERO, nullable=True))

    op.create_table(
        "personas_incumplidas",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("identificador", sa.String(20), nullable=False, index=True),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("tipo", sa.String(20), nullable=False),
        sa.Column("motivo", sa.Text, nullable=False, server_default=""),
        sa.Column("vigente", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("creado_en", TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "dictamenes_juridicos",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="borrador"),
        sa.Column("resultado", sa.String(20), nullable=False, server_default=""),
        sa.Column("motivo", sa.Text, nullable=False, server_default=""),
        sa.Column("en_listado_incumplidos", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("tiene_adeudo", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("litigio_predio", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("documentos_sin_validez", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("sancion_profepa", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("observaciones", sa.Text, nullable=False, server_default=""),
        sa.Column("elaborado_por_id", sa.Integer, _fk("usuarios.id"), nullable=False),
        sa.Column("emitido_en", TS, nullable=True),
        sa.Column("archivo_id", sa.Integer, _fk("archivos.id"), nullable=True),
        sa.Column("actualizado_en", TS, nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "puntajes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("total", sa.Integer, nullable=False),
        sa.Column("detalle", sa.JSON, nullable=False),
        sa.Column("calculado_en", TS, nullable=False, server_default=sa.func.now()),
        sa.Column("calculado_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("congelado", sa.Boolean, nullable=False, server_default=sa.false()),
    )
    op.create_table(
        "priorizaciones",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("publicacion_id", sa.Integer, _fk("publicaciones.id"), nullable=False, unique=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="propuesta"),
        sa.Column("presupuesto_total", DINERO, nullable=False),
        sa.Column("cupos_maximos", sa.Integer, nullable=False),
        sa.Column("generada_por_id", sa.Integer, _fk("usuarios.id"), nullable=False),
        sa.Column("generada_en", TS, nullable=False, server_default=sa.func.now()),
        sa.Column("enviada_en", TS, nullable=True),
    )
    op.create_table(
        "priorizacion_items",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("priorizacion_id", sa.Integer, _fk("priorizaciones.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id"), nullable=False),
        sa.Column("posicion", sa.Integer, nullable=False),
        sa.Column("puntaje", sa.Integer, nullable=False),
        sa.Column("monto", DINERO, nullable=False),
        sa.Column("resultado_propuesto", sa.String(20), nullable=False),
        sa.Column("motivo", sa.String(30), nullable=False, server_default=""),
        sa.Column("orden_lista_espera", sa.Integer, nullable=True),
        sa.Column("presupuesto_restante", DINERO, nullable=False),
    )
    op.create_table(
        "integrantes_comite",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("nombre", sa.String(200), nullable=False),
        sa.Column("cargo", sa.String(120), nullable=False),
        sa.Column("activo", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("ficticio", sa.Boolean, nullable=False, server_default=sa.true()),
    )
    op.create_table(
        "actas_comite",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("priorizacion_id", sa.Integer, _fk("priorizaciones.id"), nullable=False, unique=True),
        sa.Column("numero_acuerdo", sa.String(60), nullable=False, server_default=""),
        sa.Column("fecha_sesion", sa.Date, nullable=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="borrador"),
        sa.Column("quorum_requerido", sa.Integer, nullable=False, server_default="0"),
        sa.Column("emitida_por_id", sa.Integer, _fk("usuarios.id"), nullable=True),
        sa.Column("emitida_en", TS, nullable=True),
        sa.Column("archivo_id", sa.Integer, _fk("archivos.id"), nullable=True),
    )
    op.create_table(
        "votos_comite",
        sa.Column("acta_id", sa.Integer, _fk("actas_comite.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("integrante_id", sa.Integer, _fk("integrantes_comite.id"), primary_key=True),
        sa.Column("presente", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("voto", sa.String(20), nullable=True),
    )
    op.create_table(
        "acuerdos_comite",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("acta_id", sa.Integer, _fk("actas_comite.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("solicitud_id", sa.Integer, _fk("solicitudes.id"), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("motivo", sa.Text, nullable=False, server_default=""),
        sa.Column("modifica_propuesta", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("orden_lista_espera", sa.Integer, nullable=True),
        sa.Column("monto_aprobado", DINERO, nullable=True),
    )
    op.create_table(
        "resultados_publicados",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("publicacion_id", sa.Integer, _fk("publicaciones.id"), nullable=False, unique=True),
        sa.Column("acta_id", sa.Integer, _fk("actas_comite.id"), nullable=False),
        sa.Column("listados", sa.JSON, nullable=False),
        sa.Column("fecha_emision", sa.Date, nullable=False),
        sa.Column("publicado_por_id", sa.Integer, _fk("usuarios.id"), nullable=False),
        sa.Column("publicado_en", TS, nullable=False),
        sa.Column("archivo_id", sa.Integer, _fk("archivos.id"), nullable=True),
    )
    op.create_table(
        "resultados_items",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("resultado_id", sa.Integer, _fk("resultados_publicados.id", ondelete="CASCADE"), nullable=False, index=True),
        sa.Column("listado", sa.String(20), nullable=False),
        sa.Column("folio", sa.String(40), nullable=False),
        sa.Column("programa", sa.String(160), nullable=False),
        sa.Column("nombre_censurado", sa.String(200), nullable=False),
        sa.Column("fecha_solicitud", sa.Date, nullable=True),
        sa.Column("estado", sa.String(30), nullable=False),
        sa.Column("orden_lista_espera", sa.Integer, nullable=True),
    )


def downgrade() -> None:
    raise NotImplementedError("La separación de grupos no es reversible.")
