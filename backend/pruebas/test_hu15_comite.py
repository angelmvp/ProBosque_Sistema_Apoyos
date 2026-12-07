"""HU-15: comité con votos de integrantes ficticios, acuerdos por solicitud y acta inmutable."""
import pytest
from sqlalchemy import select, text

from app.nucleo import base_datos
from app.nucleo.tiempo import fecha_hoy
from app.servicios.seguimiento.modelos import Notificacion
from pruebas.ayudas import hasta_acta, hasta_propuesta_enviada, registrar_votos

GRANDE = {"presupuesto_total": "1000000", "cupos_maximos": 3, "tarifa_por_ha": "8000"}


def _url(publicacion_id, sufijo=""):
    return f"/api/comite/convocatorias/{publicacion_id}{sufijo}"


def _estado(como, solicitud_id, usuario="solicitante"):
    return como(usuario).get(f"/api/solicitudes/{solicitud_id}").json()["estado"]


def _fecha():
    return fecha_hoy().isoformat()


def _estados(como, ids):
    sesion = base_datos.nueva_sesion()
    filas = dict(sesion.execute(text("SELECT id, estado FROM solicitudes")).all())
    sesion.close()
    return [filas[i] for i in ids]


def test_hu15_ca1_el_comite_aprueba_el_listado_con_fecha_y_votos(como, pdf_valido):
    """HU-15-CA-1: queda registrado el acuerdo con fecha y votos; las solicitudes cambian de estado."""
    publicacion_id, (a, b, c, d) = hasta_acta(como, pdf_valido)
    assert _estados(como, [a, b, c, d]) == ["aprobada", "aprobada", "lista_espera", "aprobada"]
    detalle = como("direccion.general").get(_url(publicacion_id)).json()
    assert detalle["acta"]["estado"] == "emitida" and detalle["acta"]["fecha_sesion"] == _fecha()
    assert detalle["acta"]["numero_acuerdo"].startswith("ACUERDO-CC-")
    assert detalle["resumen"]["a_favor"] == 5 and detalle["resumen"]["presentes"] == 5
    assert [i["voto"] for i in detalle["integrantes"]] == ["a_favor"] * 5
    por_id = {x["solicitud_id"]: x for x in detalle["acuerdos"]}
    assert por_id[c]["orden_lista_espera"] == 1 and por_id[a]["monto_aprobado"] == "40000.00"
    assert por_id[c]["monto_aprobado"] is None and detalle["resumen"]["monto_aprobado"] == "96000.00"
    assert como("direccion.restauracion").get(
        f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").json()["estado"] == "cerrada"


def test_hu15_ca2_una_solicitud_sin_dictamen_juridico_favorable_no_se_aprueba(como, pdf_valido):
    """HU-15-CA-2: defensa ante datos alterados (la propuesta solo trae factibles, así que se altera el dictamen)."""
    publicacion_id, (a, *_) = hasta_propuesta_enviada(como, pdf_valido)
    sesion = base_datos.nueva_sesion()
    sesion.execute(text("UPDATE dictamenes_juridicos SET resultado = 'no_procedente' WHERE solicitud_id = :i"),
                   {"i": a})
    sesion.commit()
    sesion.close()
    secretaria = como("direccion.general")
    secretaria.put(_url(publicacion_id, "/acuerdos"), json={"fecha_sesion": _fecha()})
    registrar_votos(como, publicacion_id)
    r = secretaria.post(_url(publicacion_id, "/acta/emitir"))
    assert r.status_code == 422
    assert any("dictamen jurídico procedente" in c["mensaje"] for c in r.json()["campos"])
    assert _estados(como, [a]) == ["factible"]


def test_hu15_ca3_todo_cambio_frente_a_la_propuesta_exige_motivo(como, pdf_valido):
    """HU-15-CA-3."""
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    r = secretaria.put(_url(publicacion_id, "/acuerdos"), json={"acuerdos": [
        {"solicitud_id": d, "decision": "no_aprobada"}]})
    assert r.status_code == 422 and r.json()["campos"][0]["campo"] == "acuerdos[0].motivo"
    r = secretaria.put(_url(publicacion_id, "/acuerdos"), json={"fecha_sesion": _fecha(), "acuerdos": [
        {"solicitud_id": d, "decision": "no_aprobada", "motivo": "Incumple un requisito de campo."},
        {"solicitud_id": a, "decision": "aprobada"}]})  # mantener lo propuesto no exige motivo
    assert r.status_code == 200, r.text
    por_id = {x["solicitud_id"]: x for x in r.json()["acuerdos"]}
    assert por_id[d]["modifica_propuesta"] is True and por_id[a]["modifica_propuesta"] is False
    registrar_votos(como, publicacion_id)
    assert secretaria.post(_url(publicacion_id, "/acta/emitir")).status_code == 200
    assert _estados(como, [a, b, c, d]) == ["aprobada", "aprobada", "lista_espera", "no_aprobada"]


def test_hu15_ca3_la_decision_y_la_solicitud_deben_ser_validas(como, pdf_valido):
    publicacion_id, (a, *_) = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    assert secretaria.put(_url(publicacion_id, "/acuerdos"), json={"acuerdos": [
        {"solicitud_id": a, "decision": "quizá"}]}).status_code == 422
    assert secretaria.put(_url(publicacion_id, "/acuerdos"), json={"acuerdos": [
        {"solicitud_id": 99999, "decision": "aprobada"}]}).status_code == 422
    assert secretaria.put(_url(publicacion_id, "/acuerdos"), json={
        "fecha_sesion": "2999-01-01"}).status_code == 422


def test_hu15_ca4_no_se_emite_si_se_exceden_los_cupos(como, pdf_valido):
    """HU-15-CA-4: con presupuesto de sobra, aprobar a la lista de espera por cupo rebasa los cupos."""
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido, priorizacion=GRANDE)
    secretaria = como("direccion.general")
    secretaria.put(_url(publicacion_id, "/acuerdos"), json={"fecha_sesion": _fecha(), "acuerdos": [
        {"solicitud_id": d, "decision": "aprobada", "motivo": "Atiende una zona prioritaria."}]})
    registrar_votos(como, publicacion_id)
    r = secretaria.post(_url(publicacion_id, "/acta/emitir"))
    assert r.status_code == 422
    assert [c_["mensaje"] for c_ in r.json()["campos"]] == ["Las aprobadas (4) superan los cupos (3)."]


def test_hu15_ca4_no_se_emite_si_se_excede_el_presupuesto(como, pdf_valido):
    """HU-15-CA-4: mover a la espera por presupuesto hacia aprobada rebasa el presupuesto."""
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    secretaria.put(_url(publicacion_id, "/acuerdos"), json={"fecha_sesion": _fecha(), "acuerdos": [
        {"solicitud_id": d, "decision": "no_aprobada", "motivo": "Libera un cupo."},
        {"solicitud_id": c, "decision": "aprobada", "motivo": "Zona prioritaria."}]})
    registrar_votos(como, publicacion_id)
    r = secretaria.post(_url(publicacion_id, "/acta/emitir"))
    assert r.status_code == 422 and "supera el presupuesto" in r.json()["campos"][0]["mensaje"]


@pytest.mark.parametrize("kwargs,fragmento", [
    ({"a_favor": 2}, "No hay quórum"),              # 2 de 5 presentes: se requieren 3
    ({"a_favor": 2, "en_contra": 2}, "no superan"),  # 4 presentes, empate
    ({"a_favor": 1, "en_contra": 2}, "no superan"),  # más en contra
    ({"a_favor": 1, "abstenciones": 2}, None),       # 3 presentes y 1 a favor sin votos en contra: pasa
])
def test_hu15_ca4_quorum_y_votos(como, pdf_valido, kwargs, fragmento):
    """HU-15-CA-4: se exige quórum (presentes > la mitad) y más votos a favor que en contra."""
    publicacion_id, _ = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    secretaria.put(_url(publicacion_id, "/acuerdos"), json={"fecha_sesion": _fecha()})
    registrar_votos(como, publicacion_id, **kwargs)
    r = secretaria.post(_url(publicacion_id, "/acta/emitir"))
    if fragmento is None:
        assert r.status_code == 200, r.text
    else:
        assert r.status_code == 422 and fragmento in r.json()["campos"][0]["mensaje"]


def test_hu15_sin_votos_ni_fecha_no_se_emite(como, pdf_valido):
    publicacion_id, _ = hasta_propuesta_enviada(como, pdf_valido)
    r = como("direccion.general").post(_url(publicacion_id, "/acta/emitir"))
    assert r.status_code == 422
    assert {c["campo"] for c in r.json()["campos"]} == {"votos", "fecha_sesion"}


def test_hu15_votos_validos(como, pdf_valido):
    publicacion_id, _ = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    integrante = secretaria.get(_url(publicacion_id)).json()["integrantes"][0]["id"]
    for voto in ({"integrante_id": integrante, "presente": True, "voto": None},
                 {"integrante_id": integrante, "presente": False, "voto": "a_favor"},
                 {"integrante_id": 99999, "presente": True, "voto": "a_favor"}):
        assert secretaria.put(_url(publicacion_id, "/votos"), json={"votos": [voto]}).status_code == 422
    ok = secretaria.put(_url(publicacion_id, "/votos"), json={"votos": [
        {"integrante_id": integrante, "presente": True, "voto": "abstencion"}]})
    assert ok.status_code == 200 and ok.json()["integrantes"][0]["voto"] == "abstencion"
    assert ok.json()["acta"]["quorum_requerido"] == 3


def test_hu15_ca5_el_acta_emitida_es_inmutable_y_va_al_expediente_de_cada_solicitud(como, pdf_valido):
    """HU-15-CA-5: número, fecha, PDF en el expediente de cada solicitud afectada y notificación."""
    publicacion_id, ids = hasta_acta(como, pdf_valido)
    secretaria = como("direccion.general")
    assert secretaria.put(_url(publicacion_id, "/acuerdos"), json={}).status_code == 409
    assert secretaria.put(_url(publicacion_id, "/votos"), json={"votos": []}).status_code == 409
    assert secretaria.post(_url(publicacion_id, "/acta/emitir")).status_code == 409
    pdf = secretaria.get(_url(publicacion_id, "/acta/archivo"))
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert b"ACUERDO-CC-" in pdf.content and b"CC2026" in pdf.content
    assert b"Ejemplo" not in pdf.content and b"Sof" not in pdf.content  # sin nombres de personas
    expedientes = secretaria.get("/api/expedientes").json()
    assert len(expedientes) == 4
    for e in expedientes:
        documentos = secretaria.get(f"/api/expedientes/{e['id']}").json()["documentos"]
        assert any(d.get("tipo") == "acta_comite" for d in documentos), e["folio"]
    sesion = base_datos.nueva_sesion()
    avisos = list(sesion.scalars(select(Notificacion).where(Notificacion.tipo == "acta_comite")))
    sesion.close()
    assert len(avisos) == 4 and any("lista de espera" in a.cuerpo and "lugar" in a.cuerpo for a in avisos)


def test_hu15_la_propuesta_debe_estar_enviada_al_comite(como, pdf_valido):
    from pruebas.ayudas import hasta_factible
    hasta_factible(como, pdf_valido, priorizacion={"presupuesto_total": "1000", "cupos_maximos": 1, "tarifa_por_ha": "1"})
    publicacion_id = como("direccion.general").get("/api/priorizacion/convocatorias").json()["convocatorias"][0]["id"]
    como("direccion.general").post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta")
    assert como("direccion.general").get(_url(publicacion_id)).status_code == 409  # sigue en propuesta
    assert como("direccion.general").get("/api/comite/convocatorias").json()["convocatorias"] == []


def test_hu15_ca6_solo_direccion_general_ejecuta_el_comite(como, pdf_valido):
    """HU-15-CA-6."""
    publicacion_id, (a, *_) = hasta_propuesta_enviada(como, pdf_valido)
    for usuario in ("direccion.restauracion", "unidad.juridica", "delegacion.toluca", "solicitante", "finanzas",
                    "tecnico.dictaminador"):
        c = como(usuario)
        assert c.get("/api/comite/convocatorias").status_code == 403, usuario
        assert c.get(_url(publicacion_id)).status_code == 403, usuario
        assert c.put(_url(publicacion_id, "/acuerdos"), json={}).status_code == 403, usuario
        assert c.put(_url(publicacion_id, "/votos"), json={"votos": []}).status_code == 403, usuario
        assert c.post(_url(publicacion_id, "/acta/emitir")).status_code == 403, usuario
        assert c.get(_url(publicacion_id, "/acta/archivo")).status_code == 403, usuario
    assert como("direccion.general").get("/api/comite/convocatorias").json()["convocatorias"][0]["id"] == publicacion_id
