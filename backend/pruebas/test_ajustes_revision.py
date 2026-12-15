"""Ajustes de la revisión del profesor al Sprint 2 (prefolio/folio, convocatoria única, borrador
único, formularios 501/502, revisión por documento, acuses y expediente)."""
import io
import threading
from datetime import date, timedelta

import pytest

from pruebas.ayudas import (
    borrador, completar, datos_501, datos_502, enviar, publicar_si_falta, revisar_todo,
)

ANIO = date.today().year


def _recibir(como, pdf, programa="capturando_carbono", municipio="Toluca"):
    """Envía una solicitud completa y la recibe la delegación; devuelve (solicitante, id, respuesta)."""
    cliente, solicitud_id = borrador(como, programa, municipio)
    enviar(cliente, solicitud_id, pdf)
    delegacion = como("delegacion.toluca")
    revisar_todo(delegacion, solicitud_id)
    respuesta = delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={})
    assert respuesta.status_code == 200, respuesta.text
    return cliente, solicitud_id, respuesta.json()


# ---------------- 1. Prefolio y folio ----------------

def test_prefolio_consecutivo_por_programa_y_anio(como):
    cliente, primera = borrador(como)
    assert cliente.get(f"/api/solicitudes/{primera}").json()["prefolio"] == f"PRE-CC{ANIO}-01"
    assert cliente.delete(f"/api/solicitudes/{primera}").status_code == 204
    cliente, segunda = borrador(como)
    # el consecutivo no se reutiliza al descartar
    assert cliente.get(f"/api/solicitudes/{segunda}").json()["prefolio"] == f"PRE-CC{ANIO}-02"
    cliente.delete(f"/api/solicitudes/{segunda}")
    cliente, otra = borrador(como, "plantaciones_sustentables")
    assert cliente.get(f"/api/solicitudes/{otra}").json()["prefolio"] == f"PRE-PS{ANIO}-01"


def test_folio_definitivo_al_recibir_y_expediente_con_el_mismo_folio(como, pdf_valido):
    cliente, solicitud_id, recibida = _recibir(como, pdf_valido)
    assert recibida["estado"] == "recibida"
    assert recibida["folio"] == f"CC{ANIO}-01"
    assert recibida["prefolio"] == f"PRE-CC{ANIO}-01"
    director = como("direccion.general")
    expedientes = director.get("/api/expedientes").json()
    assert [e["folio"] for e in expedientes if e["folio"] == recibida["folio"]] == [recibida["folio"]]
    detalle = director.get(f"/api/expedientes/{expedientes[-1]['id']}").json()
    assert detalle["folio"] == recibida["folio"] and detalle["solicitud_id"] == solicitud_id
    assert detalle["prefolio"] == recibida["prefolio"]


def test_folio_consecutivo_por_programa(como, pdf_valido):
    _recibir(como, pdf_valido)
    _, _, segunda = _recibir(como, pdf_valido)
    assert segunda["folio"] == f"CC{ANIO}-02"
    publicar_si_falta(como, "plantaciones_sustentables")
    cliente, solicitud_id = borrador(como, "plantaciones_sustentables")
    cliente.put(f"/api/solicitudes/{solicitud_id}", json={
        "datos_501": datos_501(superficies={"ps_maderable": "5"}), "datos_502": datos_502(),
        "aviso_privacidad": True})
    for requisito in ("identificacion", "curp", "propiedad"):
        cliente.post(f"/api/solicitudes/{solicitud_id}/documentos", data={"requisito": requisito},
                     files={"archivo": ("d.pdf", io.BytesIO(pdf_valido), "application/pdf")})
    cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/2/validar")
    assert cliente.post(f"/api/solicitudes/{solicitud_id}/enviar").status_code == 200
    delegacion = como("delegacion.toluca")
    revisar_todo(delegacion, solicitud_id)
    folio = delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={}).json()["folio"]
    assert folio == f"PS{ANIO}-01"


def test_consecutivo_atomico_con_solicitudes_simultaneas():
    from app.nucleo import base_datos
    from app.servicios.catalogo.modelos import Programa
    from app.servicios.solicitudes import folios
    from sqlalchemy import select

    sesion = base_datos.nueva_sesion()
    programa_id = sesion.scalar(select(Programa.id).where(Programa.clave == "capturando_carbono"))
    sesion.close()
    resultados: list[int] = []

    def tomar():
        s = base_datos.nueva_sesion()
        resultados.append(folios._siguiente(s, programa_id, 2099, "folio"))
        s.commit()
        s.close()

    hilos = [threading.Thread(target=tomar) for _ in range(12)]
    [h.start() for h in hilos]
    [h.join() for h in hilos]
    assert sorted(resultados) == list(range(1, 13))


# ---------------- 2. Convocatorias ----------------

def _publicar(director, programa, desde, hasta, accion="publicar", pdf=None):
    from app.semillas.pdf_demo import generar_pdf
    hoy = date.today()
    return director.post("/api/publicaciones", data={
        "programa": programa, "titulo": f"Conv {desde}..{hasta}", "accion": accion,
        "vigencia_inicio": (hoy + timedelta(days=desde)).isoformat(),
        "vigencia_fin": (hoy + timedelta(days=hasta)).isoformat(),
    }, files={"archivo": ("c.pdf", io.BytesIO(pdf or generar_pdf("x", ["y"])), "application/pdf")})


def test_solo_una_convocatoria_activa_por_programa(como):
    director = como("direccion.general")
    assert _publicar(director, "capturando_carbono", -5, 30).status_code == 201
    traslape = _publicar(director, "capturando_carbono", 10, 60)
    assert traslape.status_code == 409
    assert "Conv -5..30" in traslape.json()["mensaje"]
    # sin traslape sí se puede (queda programada) y otro programa no se afecta
    assert _publicar(director, "capturando_carbono", 31, 90).status_code == 201
    assert _publicar(director, "plantaciones_sustentables", 10, 60).status_code == 201


def test_borrador_puede_traslaparse_pero_no_publicarse(como):
    director = como("direccion.general")
    assert _publicar(director, "capturando_carbono", -5, 30).status_code == 201
    borrador_ = _publicar(director, "capturando_carbono", 0, 20, accion="borrador")
    assert borrador_.status_code == 201
    assert director.post(f"/api/publicaciones/{borrador_.json()['id']}/publicar").status_code == 409


def test_convocatoria_vigente_nueva_aparece_de_inmediato_en_el_portal(cliente, publicar):
    assert cliente.get("/api/publico/programas?estado=vigente").json() == []
    publicar("capturando_carbono")
    abiertos = cliente.get("/api/publico/programas?estado=vigente").json()
    assert [p["clave"] for p in abiertos] == ["capturando_carbono"]
    assert abiertos[0]["convocatoria_abierta"] is True


def test_solo_se_solicita_con_convocatoria_vigente(como, publicar):
    cliente = como("solicitante")
    programas = cliente.get("/api/solicitudes/catalogos/programas").json()
    cc = next(p for p in programas if p["clave"] == "capturando_carbono")
    assert cc["convocatoria_vigente"] is False
    municipio = cliente.get("/api/solicitudes/catalogos/municipios").json()[0]
    datos = {"programa_id": cc["id"], "municipio_id": municipio["id"]}
    assert cliente.post("/api/solicitudes", json=datos).status_code == 409
    publicar("capturando_carbono", desde=-100, hasta=-10)  # histórica: tampoco permite solicitudes
    assert cliente.post("/api/solicitudes", json=datos).status_code == 409
    publicar("capturando_carbono", desde=0, hasta=20)
    respuesta = cliente.post("/api/solicitudes", json=datos)
    assert respuesta.status_code == 201
    assert respuesta.json()["convocatoria"]["vigencia_fin"] == (date.today() + timedelta(days=20)).isoformat()


# ---------------- 3. Borradores ----------------

def test_un_solo_borrador_por_usuario_y_descarte(como):
    cliente, primero = borrador(como)
    programas = cliente.get("/api/solicitudes/catalogos/programas").json()
    municipio = cliente.get("/api/solicitudes/catalogos/municipios").json()[0]
    intento = cliente.post("/api/solicitudes", json={
        "programa_id": programas[0]["id"], "municipio_id": municipio["id"]})
    assert intento.status_code == 409
    assert intento.json()["campos"] == [{"campo": "borrador_id", "mensaje": str(primero)}]
    assert cliente.get("/api/solicitudes/borrador").json()["id"] == primero
    assert cliente.delete(f"/api/solicitudes/{primero}").status_code == 204
    assert cliente.get(f"/api/solicitudes/{primero}").status_code == 404
    assert cliente.get("/api/solicitudes/borrador").json() is None
    assert borrador(como)[1] != primero


def test_no_se_descarta_una_solicitud_enviada(como, pdf_valido):
    cliente, solicitud_id = borrador(como)
    enviar(cliente, solicitud_id, pdf_valido)
    assert cliente.delete(f"/api/solicitudes/{solicitud_id}").status_code == 409


# ---------------- 4. Paso 1 (501) ----------------

def _guardar_501(cliente, solicitud_id, **cambios):
    datos = {**datos_501(), **cambios}
    return cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_501": datos})


def test_campos_segun_tipo_de_persona(como):
    cliente, solicitud_id = borrador(como)
    personas = {
        "solicitante": {"nombre": "A", "primer_apellido": "B"},
        "secretario": {"nombre": "S", "primer_apellido": "S"},
        "tesorero": {"nombre": "T", "primer_apellido": "T"},
        "segunda_beneficiaria": {"nombre": "Z", "primer_apellido": "Z"},
    }
    guardado = _guardar_501(cliente, solicitud_id, personas=personas, denominacion="Ejido X").json()
    assert set(guardado["datos_501"]["personas"]) == {"solicitante", "segunda_beneficiaria"}
    assert guardado["datos_501"]["denominacion"] == ""
    guardado = _guardar_501(cliente, solicitud_id, tipo_persona="nucleo_agrario", personas=personas,
                            denominacion="Ejido X").json()
    assert set(guardado["datos_501"]["personas"]) == set(personas)
    sin_nombre = _guardar_501(cliente, solicitud_id, tipo_persona="sociedad", personas=personas,
                              denominacion="").json()
    assert sin_nombre["datos_501"]["denominacion"] == ""
    campos = cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar").json()["campos"]
    assert {"campo": "datos_501.denominacion", "mensaje": "Campo obligatorio"} in campos


def test_suma_de_superficies_debe_igualar_el_total(como):
    cliente, solicitud_id = borrador(como)
    for conceptos, bien in (({"cc_reforestacion": "3"}, False), ({"cc_reforestacion": "6"}, False),
                            ({"cc_reforestacion": "3", "cc_maderable": "2"}, True)):
        _guardar_501(cliente, solicitud_id, superficies=conceptos)
        r = cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar")
        mensajes = [c["mensaje"] for c in r.json().get("campos", []) if c["campo"] == "datos_501.superficies"]
        assert (not mensajes) is bien, mensajes
    _guardar_501(cliente, solicitud_id, superficies={"cc_reforestacion": "3"})
    r = cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar")
    assert "La suma de los conceptos (3 ha) debe ser igual a la superficie total (5 ha)." in [
        c["mensaje"] for c in r.json()["campos"]]


def test_refrendos_dinamicos_con_los_tres_anios_previos(como):
    cliente, solicitud_id = borrador(como)
    detalle = cliente.get(f"/api/solicitudes/{solicitud_id}").json()
    assert detalle["anio_convocatoria"] == ANIO
    assert detalle["anios_refrendo"] == [ANIO - 3, ANIO - 2, ANIO - 1]

    def probar(filas, aplica="si"):
        _guardar_501(cliente, solicitud_id, refrendo={"aplica": aplica, "folios": filas})
        r = cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar")
        return [c for c in r.json().get("campos", []) if c["campo"].startswith("datos_501.refrendo")]

    assert probar([{"anio": ANIO - 1, "folio": "REF-2025-0001"}, {"anio": ANIO - 3, "folio": "REF-2023-0001"}]) == []
    assert probar([{"anio": ANIO, "folio": "F-1"}])[0]["campo"].endswith("anio")  # el año de la convocatoria no
    assert "repetido" in probar([{"anio": ANIO - 1, "folio": "REF-2025-0001"}, {"anio": ANIO - 1, "folio": "b"}])[0]["mensaje"]
    assert probar([{"anio": ANIO - 1, "folio": ""}])[0]["campo"].endswith("folio")
    assert probar([], "si")[0]["campo"] == "datos_501.refrendo"
    assert probar([{"anio": 1999, "folio": "x"}], "no") == []  # "no" limpia las filas


def test_conceptos_con_anio_se_calculan_con_la_misma_regla(como):
    cliente, _ = borrador(como, "plantaciones_sustentables")
    conceptos = cliente.get(
        "/api/solicitudes/catalogos/conceptos?programa=plantaciones_sustentables&anio=2027").json()
    nombres = " ".join(c["nombre"] for c in conceptos)
    assert "2024" in nombres and "2026" in nombres and "2023" not in nombres


def test_grupos_son_registros_independientes_y_ninguno_es_exclusivo(como):
    from app.nucleo import base_datos
    from sqlalchemy import text
    cliente, solicitud_id = borrador(como)
    grupos = ["Personas repatriadas", "Mujeres", "Pueblos y comunidades indígenas"]
    guardado = _guardar_501(cliente, solicitud_id, grupos=grupos + ["Ninguno"]).json()
    assert guardado["datos_501"]["grupos"] == ["Ninguno"]  # Ninguno desmarca el resto
    _guardar_501(cliente, solicitud_id, grupos=grupos)
    sesion = base_datos.nueva_sesion()
    filas = sesion.execute(text(
        "SELECT g.nombre, g.peso FROM solicitud_grupos sg JOIN grupos_prioritarios g ON g.id = sg.grupo_id "
        "WHERE sg.solicitud_id = :s"), {"s": solicitud_id}).all()
    sesion.close()
    assert {f[0] for f in filas} == set(grupos) and all(f[1] is None for f in filas)
    assert _guardar_501(cliente, solicitud_id, grupos=["Grupo inventado"]).status_code == 422
    campos = cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar").json()
    assert campos.get("estado") == "borrador"


def test_certificado_depende_de_pmf_vigente(como):
    cliente, solicitud_id = borrador(como)
    guardado = _guardar_501(cliente, solicitud_id, pmf_vigente="no", cuenta_certificado="si",
                            tipo_certificado="X").json()["datos_501"]
    assert guardado["cuenta_certificado"] == "" and guardado["tipo_certificado"] == ""
    guardado = _guardar_501(cliente, solicitud_id, pmf_vigente="si", cuenta_certificado="no",
                            tipo_certificado="X").json()["datos_501"]
    assert guardado["tipo_certificado"] == ""
    _guardar_501(cliente, solicitud_id, pmf_vigente="si", cuenta_certificado="si", tipo_certificado="")
    campos = cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar").json()["campos"]
    assert any(c["campo"] == "datos_501.tipo_certificado" for c in campos)


# ---------------- 5. Paso 2 (502) ----------------

def test_502_fecha_lugar_y_nombre_los_pone_el_sistema(como):
    cliente, solicitud_id = borrador(como)
    manipulado = {**datos_502(), "lugar_fecha": "Luna, 01/01/1999", "nombre_beneficiario": "Otra Persona",
                  "fecha_elaboracion": "1999-01-01T00:00:00"}
    r = cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_502": manipulado,
                                                              "aviso_privacidad": True})
    assert r.status_code == 200
    guardado = r.json()["datos_502"]
    assert guardado["nombre_beneficiario"] == "Sofía Prueba Ejemplo"
    assert guardado["lugar_elaboracion"] == "Toluca, Estado de México"
    assert guardado["fecha_elaboracion"].startswith(date.today().isoformat())
    assert "1999" not in guardado["lugar_fecha"] and guardado["lugar_fecha"].startswith("Toluca, Estado de México")
    assert not any(k.startswith("folio_refrendo") for k in guardado)
    # el paso 2 ya no exige capturar esos campos
    assert cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/2/validar").status_code == 200


def test_502_municipio_del_catalogo_solo_cuando_la_entidad_es_edomex(como):
    cliente, solicitud_id = borrador(como)
    inventado = {**datos_502(), "municipio": "Villa Inventada"}
    r = cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_502": inventado})
    assert r.status_code == 422 and r.json()["campos"][0]["campo"] == "datos_502.municipio"
    otra = {**datos_502(), "municipio": "Villa Inventada", "entidad": "Michoacán"}
    assert cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_502": otra}).status_code == 200


# ---------------- 6. Autollenado ----------------

def test_autollenado_deshabilitado_por_defecto(como):
    cliente, solicitud_id = borrador(como)
    assert cliente.get("/api/solicitudes/configuracion").json() == {"autollenado": False}
    assert cliente.post(f"/api/solicitudes/{solicitud_id}/autollenar/1").status_code == 404


@pytest.mark.parametrize("programa,tipo", [
    ("capturando_carbono", "propietario"), ("capturando_carbono", "nucleo_agrario"),
    ("plantaciones_sustentables", "sociedad"), ("restauracion_hidrologico_forestal", "poseedor"),
])
def test_autollenado_recorre_el_flujo_con_las_mismas_validaciones(como, monkeypatch, programa, tipo):
    from app.nucleo.configuracion import obtener_configuracion
    monkeypatch.setenv("HABILITAR_AUTOLLENADO", "true")
    obtener_configuracion.cache_clear()
    try:
        cliente, solicitud_id = borrador(como, programa)
        assert cliente.get("/api/solicitudes/configuracion").json() == {"autollenado": True}
        datos = cliente.post(f"/api/solicitudes/{solicitud_id}/autollenar/1?tipo_persona={tipo}").json()
        assert cliente.put(f"/api/solicitudes/{solicitud_id}", json=datos).status_code == 200
        assert cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar").status_code == 200
        datos = cliente.post(f"/api/solicitudes/{solicitud_id}/autollenar/2").json()
        assert cliente.put(f"/api/solicitudes/{solicitud_id}", json=datos).status_code == 200
        assert cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/2/validar").status_code == 200
        for paso in (3, 4):
            assert cliente.post(f"/api/solicitudes/{solicitud_id}/autollenar/{paso}").status_code == 200
            assert cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/{paso}/validar").status_code == 200
        assert cliente.get(f"/api/solicitudes/{solicitud_id}/resumen").json()["completo"] is True
        assert cliente.post(f"/api/solicitudes/{solicitud_id}/enviar").status_code == 200
    finally:
        monkeypatch.delenv("HABILITAR_AUTOLLENADO")
        obtener_configuracion.cache_clear()


# ---------------- 7-9. Acuses y revisión por documento ----------------

def test_acuse_de_envio_con_prefolio_visible_y_descargable(como, pdf_valido):
    cliente, solicitud_id = borrador(como)
    cuerpo = enviar(cliente, solicitud_id, pdf_valido)
    assert cuerpo["acuse_envio_disponible"] is True and cuerpo["acuse_disponible"] is False
    ver = cliente.get(f"/api/solicitudes/{solicitud_id}/acuse-envio")
    assert ver.status_code == 200 and ver.headers["content-type"] == "application/pdf"
    assert ver.headers["content-disposition"].startswith("inline")
    assert cuerpo["prefolio"].encode() in ver.content and b"ACUSE DE ENV" in ver.content
    descarga = cliente.get(f"/api/solicitudes/{solicitud_id}/acuse-envio?descargar=true")
    assert descarga.headers["content-disposition"].startswith("attachment")
    delegacion = como("delegacion.toluca")
    assert delegacion.get(f"/api/recepcion/solicitudes/{solicitud_id}/acuse-envio/archivo").status_code == 200
    assert cliente.get(f"/api/solicitudes/{solicitud_id}/acuse").status_code == 404  # aún sin recepción


def test_acuse_de_recepcion_se_ve_y_descarga_en_ambas_pantallas(como, pdf_valido):
    cliente, solicitud_id, recibida = _recibir(como, pdf_valido)
    assert recibida["acuse_disponible"] is True
    delegacion = como("delegacion.toluca")
    rutas = (
        (cliente, f"/api/solicitudes/{solicitud_id}/acuse"),
        (delegacion, f"/api/recepcion/solicitudes/{solicitud_id}/acuse/archivo"),
    )
    contenidos = []
    for quien, ruta in rutas:
        ver = quien.get(ruta)
        assert ver.status_code == 200 and ver.headers["content-type"] == "application/pdf"
        assert ver.headers["content-disposition"].startswith("inline")
        assert quien.get(f"{ruta}?descargar=true").headers["content-disposition"].startswith("attachment")
        assert recibida["folio"].encode() in ver.content and b"ACUSE DE RECEPCI\xd3N" in ver.content
        contenidos.append(ver.content)
    assert contenidos[0] == contenidos[1]  # inmutable: el mismo documento para los dos
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["folio"] == recibida["folio"]


def test_revision_por_documento_exige_observacion_y_bloquea_el_folio(como, pdf_valido):
    cliente, solicitud_id = borrador(como)
    enviar(cliente, solicitud_id, pdf_valido)
    delegacion = como("delegacion.toluca")
    url = f"/api/recepcion/solicitudes/{solicitud_id}/documentos/curp/revision"
    assert delegacion.put(url, json={"resultado": "no_cumple", "observacion": " "}).status_code == 422
    assert delegacion.put(url, json={"resultado": "quizá"}).status_code == 422
    revisar_todo(delegacion, solicitud_id)
    assert delegacion.get(f"/api/recepcion/solicitudes/{solicitud_id}").json()["puede_generar_folio"] is True
    r = delegacion.put(url, json={"resultado": "no_cumple", "observacion": "No es legible."})
    assert r.json()["puede_generar_folio"] is False and r.json()["pendientes_revision"] == ["curp"]
    curp = next(d for d in r.json()["documentos"] if d["clave"] == "curp")
    assert curp["resultado"] == "no_cumple" and curp["observacion"] == "No es legible."
    registrada = delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir",
                                 json={"observacion": "Falta CURP legible."}).json()
    assert registrada["estado"] == "con_faltantes"
    assert registrada["folio"] is None and registrada["acuse_disponible"] is False
    assert cliente.get(f"/api/solicitudes/{solicitud_id}/acuse").status_code == 404
    # el solicitante ve qué documento no cumplió y por qué
    visto = cliente.get(f"/api/solicitudes/{solicitud_id}").json()
    assert visto["observacion_recepcion"] == "Falta CURP legible."
    assert any(f["clave"] == "curp" and f["observacion"] == "No es legible." for f in visto["faltantes"])


def test_sin_revision_completa_no_se_genera_folio(como, pdf_valido):
    cliente, solicitud_id = borrador(como)
    enviar(cliente, solicitud_id, pdf_valido)
    delegacion = como("delegacion.toluca")
    r = delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={}).json()
    assert r["estado"] == "con_faltantes" and r["folio"] is None


def test_recepciones_ya_no_tiene_los_checks_globales():
    from app.modelos import Base
    columnas = {c.name for c in Base.metadata.tables["recepciones"].columns}
    assert not columnas & {"solicitud_completa", "documentos_legibles", "corresponden_al_programa"}


# ---------------- 10. Expediente ----------------

def test_expediente_con_documentos_presentados_y_generados(como, pdf_valido):
    _, solicitud_id, recibida = _recibir(como, pdf_valido)
    delegacion = como("delegacion.toluca")
    expediente = next(e for e in delegacion.get("/api/expedientes").json() if e["folio"] == recibida["folio"])
    detalle = delegacion.get(f"/api/expedientes/{expediente['id']}").json()
    assert detalle["convocatoria"]["estado"] == "vigente"
    origenes = {(d["origen"], d["tipo"]) for d in detalle["documentos"]}
    assert ("generado", "acuse_envio") in origenes and ("generado", "acuse_recepcion") in origenes
    assert ("presentado", "identificacion") in origenes
    archivo = delegacion.get(detalle["documentos"][0]["url"])
    assert archivo.status_code == 200 and archivo.headers["content-disposition"].startswith("inline")


def test_expediente_respeta_el_alcance_por_delegacion(como, pdf_valido):
    _, solicitud_id, recibida = _recibir(como, pdf_valido, municipio="Toluca")
    director = como("direccion.general")
    expediente = next(e for e in director.get("/api/expedientes").json() if e["folio"] == recibida["folio"])
    assert director.get(f"/api/expedientes/{expediente['id']}").status_code == 200
    assert como("solicitante").get(f"/api/expedientes/{expediente['id']}").status_code == 403
    from app.nucleo import base_datos
    from app.servicios.autenticacion.modelos import Usuario
    from app.servicios.catalogo.modelos import Region
    from sqlalchemy import select
    sesion = base_datos.nueva_sesion()
    delegacion = sesion.scalar(select(Usuario).where(Usuario.correo == "delegacion.toluca@probosque.test"))
    otra = sesion.scalar(select(Region).where(Region.id != delegacion.region_id))
    delegacion.region_id = otra.id
    sesion.commit()
    sesion.close()
    ajena = como("delegacion.toluca")
    assert ajena.get(f"/api/expedientes/{expediente['id']}").status_code == 404
    assert ajena.get(f"/api/recepcion/solicitudes/{solicitud_id}").status_code == 403
