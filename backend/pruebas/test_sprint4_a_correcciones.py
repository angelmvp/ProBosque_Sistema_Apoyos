"""Sprint 4, punto a): D14 (dictamen técnico «no procede») y separación del grupo prioritario (D11)."""
import json
import os
import subprocess
import sys

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from pruebas.test_hu08_a_hu11 import BUENOS, _expediente_completo


def test_d14_dictamen_tecnico_no_procede_deja_la_solicitud_no_procedente(como, pdf_valido):
    """D14: un dictamen técnico «no procede» pasa la solicitud a no_procedente, no a dictaminada."""
    cliente, solicitud_id = _expediente_completo(como, pdf_valido)
    dictaminador = como("tecnico.dictaminador")
    entrada = {**BUENOS, "criterios": {**BUENOS["criterios"], "recibe_otro_pago_ambiental": True}}
    r = dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=entrada)
    assert r.status_code == 200, r.text
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "no_procedente"
    # sigue visible en la bandeja del técnico y en la de polígonos, con su dictamen emitido
    fila = dictaminador.get("/api/dictamenes").json()["dictamenes"][0]
    assert fila["estado"] == "emitido" and fila["resultado"] == "no_procede"
    assert dictaminador.get("/api/dictamenes/solicitudes/%d/archivo" % solicitud_id).status_code == 200
    assert [f["solicitud_id"] for f in como("tecnico.campo").get("/api/poligonos/pendientes").json()] == [solicitud_id]
    # y no se puede volver a dictaminar
    assert dictaminador.post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=BUENOS).status_code == 409


def test_d14_dictamen_favorable_sigue_en_dictaminada(como, pdf_valido):
    cliente, solicitud_id = _expediente_completo(como, pdf_valido)
    como("tecnico.dictaminador").post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=BUENOS)
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "dictaminada"


def test_d11_catalogo_separa_mujeres_e_indigenas():
    from app.nucleo import base_datos
    from app.servicios.requisitos.servicio import asegurar_catalogo
    sesion = base_datos.nueva_sesion()
    asegurar_catalogo(sesion)
    sesion.commit()
    nombres = [n for (n,) in sesion.execute(text("SELECT nombre FROM grupos_prioritarios ORDER BY orden"))]
    sesion.close()
    assert nombres[:2] == ["Mujeres", "Pueblos y comunidades indígenas"]
    assert "Mujeres / pueblos indígenas" not in nombres and nombres[-1] == "Ninguno"


def test_d11_migracion_0008_copia_vinculos_a_ambos_grupos():
    """La migración separa el grupo y copia los vínculos y los nombres de datos_501 a ambos."""
    base = make_url(os.environ["URL_BASE_DATOS"])
    nombre = "probosque_migracion"
    admin = create_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as con:
        con.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
        con.execute(text(f'CREATE DATABASE "{nombre}"'))
    url = base.set(database=nombre).render_as_string(hide_password=False)
    entorno = {**os.environ, "URL_BASE_DATOS": url}

    def alembic(destino):
        r = subprocess.run([sys.executable, "-m", "alembic", "upgrade", destino], env=entorno,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr

    try:
        alembic("0007")
        motor = create_engine(url)
        with motor.begin() as con:
            con.execute(text("INSERT INTO roles (clave, nombre) VALUES ('r', 'r')"))
            con.execute(text("INSERT INTO regiones (clave, nombre, descripcion) VALUES ('I', 'R', '')"))
            con.execute(text("INSERT INTO programas (clave, nombre, orden) VALUES ('p', 'P', 1)"))
            con.execute(text("INSERT INTO municipios (nombre, region_id) VALUES ('M', 1)"))
            con.execute(text("INSERT INTO usuarios (correo, nombre, apellido_paterno, apellido_materno, "
                             "hash_contrasena, rol_id, activo) VALUES ('a@x', 'A', '', '', 'h', 1, true)"))
            con.execute(text(
                "INSERT INTO solicitudes (solicitante_id, programa_id, municipio_id, region_id, estado, "
                "datos_501, datos_502, aviso_privacidad) VALUES (1, 1, 1, 1, 'borrador', "
                "CAST(:d AS json), CAST('{}' AS json), false)"),
                {"d": json.dumps({"grupos": ["Mujeres / pueblos indígenas", "Personas repatriadas"]})})
            viejo = con.execute(text("SELECT id FROM grupos_prioritarios WHERE nombre = "
                                     "'Mujeres / pueblos indígenas'")).scalar()
            con.execute(text("INSERT INTO solicitud_grupos VALUES (1, :g)"), {"g": viejo})
        alembic("head")
        with motor.connect() as con:
            grupos = {f[0] for f in con.execute(text(
                "SELECT g.nombre FROM solicitud_grupos sg JOIN grupos_prioritarios g ON g.id = sg.grupo_id"))}
            datos = con.execute(text("SELECT datos_501 FROM solicitudes")).scalar()
            catalogo = [f[0] for f in con.execute(text("SELECT nombre FROM grupos_prioritarios ORDER BY orden"))]
        assert grupos == {"Mujeres", "Pueblos y comunidades indígenas"}
        assert datos["grupos"] == ["Mujeres", "Pueblos y comunidades indígenas", "Personas repatriadas"]
        assert catalogo[:2] == ["Mujeres", "Pueblos y comunidades indígenas"] and catalogo[-1] == "Ninguno"
        motor.dispose()
    finally:
        with admin.connect() as con:
            con.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
        admin.dispose()
