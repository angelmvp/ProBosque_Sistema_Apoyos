"""HU-12: dictamen jurídico (Unidad Jurídica). Los criterios CA-1 y CA-2 son los del backlog."""
import pytest

from app.nucleo import base_datos
from app.servicios.juridico.modelos import PersonaIncumplida
from app.servicios.juridico.servicio import AVISO_PROFEPA
from app.servicios.seguimiento.modelos import Notificacion
from pruebas.ayudas import hasta_dictaminada, hasta_recibida, DICTAMEN_JURIDICO
from sqlalchemy import select

CURP_INCUMPLIDA = "DEMO000101HMCINC01"


def _incumplida(curp=CURP_INCUMPLIDA, tipo="incumplimiento", vigente=True):
    sesion = base_datos.nueva_sesion()
    sesion.add(PersonaIncumplida(identificador=curp, nombre="Persona ficticia", tipo=tipo,
                                 motivo="Dato ficticio de prueba.", vigente=vigente))
    sesion.commit()
    sesion.close()


def _url(solicitud_id, sufijo=""):
    return f"/api/juridico/solicitudes/{solicitud_id}{sufijo}"


def test_hu12_ca1_documentacion_completa_queda_procedente_con_fundamento(como, pdf_valido):
    """HU-12-CA-1: sin impedimentos, el dictamen queda favorable (procedente) con fundamento."""
    cliente, solicitud_id = hasta_dictaminada(como, pdf_valido)
    juridica = como("unidad.juridica")
    r = juridica.post(_url(solicitud_id, "/emitir"), json=DICTAMEN_JURIDICO)
    assert r.status_code == 200, r.text
    dictamen = r.json()["dictamen"]
    assert dictamen["resultado"] == "procedente" and dictamen["estado"] == "emitido"
    assert dictamen["motivo"] and dictamen["emitido_en"]
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "factible"


def test_hu12_ca2_adeudo_o_sancion_con_probosque_queda_no_procedente_con_motivo(como, pdf_valido):
    """HU-12-CA-2: adeudo o sanción con PROBOSQUE → no favorable con el motivo; no deja emitir procedente."""
    cliente, solicitud_id = hasta_dictaminada(como, pdf_valido)
    juridica = como("unidad.juridica")
    entrada = {**DICTAMEN_JURIDICO, "resultado": "procedente", "tiene_adeudo": True}
    r = juridica.post(_url(solicitud_id, "/emitir"), json={**entrada, "motivo": ""})
    assert r.status_code == 422 and r.json()["campos"][0]["campo"] == "motivo"
    entrada["motivo"] = "Adeudo vigente con PROBOSQUE."
    r = juridica.post(_url(solicitud_id, "/emitir"), json=entrada)  # pidió «procedente»
    assert r.status_code == 200, r.text
    assert r.json()["dictamen"]["resultado"] == "no_procedente"
    assert r.json()["dictamen"]["motivo"] == "Adeudo vigente con PROBOSQUE."
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "no_procedente"


@pytest.mark.parametrize("campo", ["litigio_predio", "documentos_sin_validez"])
def test_hu12_litigio_o_documentos_sin_validez_tambien_son_no_procedentes(como, pdf_valido, campo):
    cliente, solicitud_id = hasta_dictaminada(como, pdf_valido)
    r = como("unidad.juridica").post(_url(solicitud_id, "/emitir"), json={**DICTAMEN_JURIDICO, campo: True})
    assert r.status_code == 200 and r.json()["dictamen"]["resultado"] == "no_procedente"
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "no_procedente"


def test_hu12_ca3_la_bandeja_solo_muestra_solicitudes_dictaminadas(como, pdf_valido):
    """HU-12-CA-3."""
    _, recibida = hasta_recibida(como, pdf_valido)  # con folio pero sin dictamen técnico
    _, dictaminada = hasta_dictaminada(como, pdf_valido, usuario="solicitante2")
    filas = como("unidad.juridica").get("/api/juridico/pendientes").json()["pendientes"]
    assert [f["solicitud_id"] for f in filas] == [dictaminada]
    assert como("unidad.juridica").post(_url(recibida, "/emitir"), json=DICTAMEN_JURIDICO).status_code == 409


def test_hu12_ca4_borrador_hasta_emitir_y_el_emitido_no_se_edita(como, pdf_valido):
    """HU-12-CA-4."""
    _, solicitud_id = hasta_dictaminada(como, pdf_valido)
    juridica = como("unidad.juridica")
    r = juridica.put(_url(solicitud_id), json={"motivo": "Pendiente de revisar", "litigio_predio": True})
    assert r.status_code == 200 and r.json()["dictamen"]["estado"] == "borrador"
    assert r.json()["dictamen"]["litigio_predio"] is True
    # el borrador se puede reescribir y no cambia la solicitud
    r = juridica.put(_url(solicitud_id), json={"motivo": "Ya sin litigio"})
    assert r.json()["dictamen"]["litigio_predio"] is False
    assert juridica.post(_url(solicitud_id, "/emitir"), json=DICTAMEN_JURIDICO).status_code == 200
    assert juridica.post(_url(solicitud_id, "/emitir"), json=DICTAMEN_JURIDICO).status_code == 409
    assert juridica.put(_url(solicitud_id), json={"motivo": "otro"}).status_code == 409


def test_hu12_ca5_la_marca_de_incumplidos_se_precarga_desde_el_catalogo(como, pdf_valido):
    """HU-12-CA-5, y el jurista puede corregir la marca con motivo."""
    _incumplida(tipo="adeudo")
    _, solicitud_id = hasta_dictaminada(como, pdf_valido, curp=CURP_INCUMPLIDA)
    juridica = como("unidad.juridica")
    detalle = juridica.get(_url(solicitud_id)).json()
    assert detalle["dictamen"]["en_listado_incumplidos"] is True and detalle["dictamen"]["tiene_adeudo"] is True
    assert detalle["dictamen"]["estado"] == "sin_dictamen"  # solo se sugiere: aún no hay registro
    assert len(detalle["contexto"]["coincidencias"]) == 1
    fila = juridica.get("/api/juridico/pendientes").json()["pendientes"][0]
    assert fila["en_listado_incumplidos"] is True
    # corregir la marca exige explicarlo en observaciones
    corregido = {**DICTAMEN_JURIDICO, "en_listado_incumplidos": False, "tiene_adeudo": False}
    r = juridica.post(_url(solicitud_id, "/emitir"), json=corregido)
    assert r.status_code == 422 and r.json()["campos"][0]["campo"] == "observaciones"
    r = juridica.post(_url(solicitud_id, "/emitir"), json={**corregido, "observaciones": "Homónimo: otra persona."})
    assert r.status_code == 200 and r.json()["dictamen"]["resultado"] == "procedente"


def test_hu12_catalogo_ignora_a_quien_ya_no_esta_vigente(como, pdf_valido):
    _incumplida(vigente=False)
    _, solicitud_id = hasta_dictaminada(como, pdf_valido, curp=CURP_INCUMPLIDA)
    assert como("unidad.juridica").get(_url(solicitud_id)).json()["dictamen"]["en_listado_incumplidos"] is False


def test_hu12_ca6_sancion_profepa_no_cambia_el_resultado_y_la_respuesta_la_aclara(como, pdf_valido):
    """HU-12-CA-6: la sanción PROFEPA no descalifica; la respuesta, el PDF y el correo traen la aclaración."""
    cliente, solicitud_id = hasta_dictaminada(como, pdf_valido)
    juridica = como("unidad.juridica")
    r = juridica.post(_url(solicitud_id, "/emitir"), json={**DICTAMEN_JURIDICO, "sancion_profepa": True})
    assert r.status_code == 200, r.text
    assert r.json()["dictamen"]["resultado"] == "procedente"
    assert r.json()["dictamen"]["aviso_profepa"] == AVISO_PROFEPA
    assert r.json()["contexto"]["aviso_profepa"] == AVISO_PROFEPA
    assert cliente.get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "factible"
    sesion = base_datos.nueva_sesion()
    correo = sesion.scalar(select(Notificacion).where(Notificacion.tipo == "dictamen_juridico"))
    sesion.close()
    assert AVISO_PROFEPA in correo.cuerpo


def test_hu12_ca7_al_emitir_hay_pdf_en_el_expediente_bitacora_y_notificacion(como, pdf_valido):
    """HU-12-CA-7."""
    cliente, solicitud_id = hasta_dictaminada(como, pdf_valido)
    juridica = como("unidad.juridica")
    juridica.post(_url(solicitud_id, "/emitir"), json={**DICTAMEN_JURIDICO, "litigio_predio": True,
                                                       "motivo": "Litigio vigente sobre el predio."})
    pdf = juridica.get(_url(solicitud_id, "/archivo"))
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    expediente = como("direccion.general").get("/api/expedientes").json()[0]
    detalle = como("direccion.general").get(f"/api/expedientes/{expediente['id']}").json()
    assert any(d.get("tipo") == "dictamen_juridico" for d in detalle["documentos"])
    sesion = base_datos.nueva_sesion()
    from app.servicios.bitacora.modelos import Bitacora
    assert sesion.scalar(select(Bitacora).where(Bitacora.accion == "dictamen_juridico_emitido")) is not None
    correo = sesion.scalar(select(Notificacion).where(Notificacion.tipo == "dictamen_juridico"))
    sesion.close()
    assert correo.destinatario == "solicitante@probosque.test" and "Litigio vigente" in correo.cuerpo


def test_hu12_ca8_solo_unidad_juridica_emite(como, pdf_valido):
    """HU-12-CA-8: cualquier otro rol recibe 403; la Dirección y las demás consultan pero no emiten."""
    cliente, solicitud_id = hasta_dictaminada(como, pdf_valido)
    for usuario in ("direccion.general", "direccion.restauracion", "tecnico.dictaminador",
                    "delegacion.toluca", "finanzas"):
        c = como(usuario)
        assert c.post(_url(solicitud_id, "/emitir"), json=DICTAMEN_JURIDICO).status_code == 403, usuario
        assert c.put(_url(solicitud_id), json={}).status_code == 403, usuario
    assert cliente.get("/api/juridico/pendientes").status_code == 403
    for usuario in ("direccion.general", "direccion.restauracion"):
        assert como(usuario).get(_url(solicitud_id)).status_code == 200
    assert como("finanzas").get("/api/juridico/pendientes").status_code == 403


def test_hu12_resultado_obligatorio_si_no_hay_impedimentos(como, pdf_valido):
    _, solicitud_id = hasta_dictaminada(como, pdf_valido)
    r = como("unidad.juridica").post(_url(solicitud_id, "/emitir"), json={"motivo": "Revisado."})
    assert r.status_code == 422 and r.json()["campos"][0]["campo"] == "resultado"


def test_d10_dictamen_tecnico_guarda_las_casillas_de_viabilidad(como, pdf_valido):
    """D10: zona_prioritaria, sin_sobreposicion, primera_vez y observaciones_viabilidad quedan fijas al emitir."""
    _, solicitud_id = hasta_dictaminada(como, pdf_valido, viabilidad={
        "zona_prioritaria": True, "primera_vez": True, "observaciones_viabilidad": "Parte alta de cuenca."})
    criterios = como("tecnico.dictaminador").get(f"/api/dictamenes/solicitudes/{solicitud_id}").json()[
        "dictamen"]["criterios"]
    assert criterios["zona_prioritaria"] is True and criterios["primera_vez"] is True
    assert criterios["sin_sobreposicion"] is False
    assert criterios["observaciones_viabilidad"] == "Parte alta de cuenca."


def test_hu12_acreditaciones_del_mockup_son_necesarias_para_proceder(como, pdf_valido):
    """Pedido del equipo (mockup HU12): sin todas las acreditaciones que aplican no se emite «procedente»;
    los documentos legales del expediente se pueden ver desde el dictamen."""
    _, solicitud_id = hasta_dictaminada(como, pdf_valido)
    juridica = como("unidad.juridica")
    contexto = juridica.get(_url(solicitud_id)).json()["contexto"]
    assert set(contexto["acreditaciones"]) == {"acredita_propiedad", "identidad_coincide",
                                               "representacion_acreditada", "sin_controversia"}
    documento = next(d for d in contexto["documentos_legales"] if d["url_archivo"])
    assert juridica.get(documento["url_archivo"]).status_code == 200
    r = juridica.post(_url(solicitud_id, "/emitir"), json={**DICTAMEN_JURIDICO, "acredita_propiedad": False})
    assert r.status_code == 422 and r.json()["campos"][0]["campo"] == "acreditaciones"
    r = juridica.post(_url(solicitud_id, "/emitir"), json=DICTAMEN_JURIDICO)
    assert r.status_code == 200 and r.json()["dictamen"]["acredita_propiedad"] is True


def test_hu12_lista_de_dictamenes_juridicos_emitidos(como, pdf_valido):
    """Pedido del equipo: los dictámenes jurídicos emitidos se consultan aparte de la bandeja."""
    _, solicitud_id = hasta_dictaminada(como, pdf_valido)
    juridica = como("unidad.juridica")
    assert juridica.get("/api/juridico/emitidos").json()["emitidos"] == []
    assert juridica.post(_url(solicitud_id, "/emitir"), json=DICTAMEN_JURIDICO).status_code == 200
    filas = juridica.get("/api/juridico/emitidos").json()["emitidos"]
    assert [(f["solicitud_id"], f["resultado"]) for f in filas] == [(solicitud_id, "procedente")]
    assert juridica.get("/api/juridico/pendientes").json()["pendientes"] == []
    assert como("finanzas").get("/api/juridico/emitidos").status_code == 403
