"""Entrega 2 de 3 programas completos: CLABE (HU-19), incumplimientos (HU-25), sustitución (HU-35) y consulta (HU-28).

CA-1 y CA-2 son los del backlog; del CA-3 en adelante, los del plan (`docs/plan-flujos-completos-3.md`).
"""
import io
from datetime import date, timedelta

import pytest

from app.nucleo import base_datos
from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.tiempo import fecha_hoy
from app.servicios.contratos.clabe import clabe_valida, digito_verificador, enmascarar
from pruebas.ayudas import (
    FOTO, PRIORIZACION_CICLO, VIABILIDAD_CICLO, _pdf, calcular_apoyo, contrato_hasta_liberado, entregar_informe,
    hasta_acta, hasta_contratada, solicitar_y_pagar, verificar_en_campo,
)

CC, PS = "capturando_carbono", "plantaciones_sustentables"
MENSAJE_NO_ENCONTRADO = "No se encontró una solicitud con ese folio."


def _clabe(base17: str = "01218000011835971") -> str:
    return base17 + str(digito_verificador(base17))


def _evidencia(nombre="evidencia.png"):
    return [("evidencias", (nombre, io.BytesIO(FOTO), "image/png"))]


def _incidencia(como, solicitud_id, accion="baja", evidencias=True, causa="otra", usuario="unidad.juridica"):
    return como(usuario).post(f"/api/incidencias/solicitudes/{solicitud_id}", data={
        "causa": causa, "fecha_deteccion": fecha_hoy().isoformat(), "descripcion": "No cumplió lo pactado.",
        "accion": accion}, files=_evidencia() if evidencias else None)


def _estado(como, solicitud_id, usuario="solicitante"):
    return como(usuario).get(f"/api/solicitudes/{solicitud_id}").json()["estado"]


def _folio(como, solicitud_id, usuario="solicitante"):
    return como(usuario).get(f"/api/solicitudes/{solicitud_id}").json()["folio"]


def _guardar_clabe(como, solicitud_id, clabe=None, usuario="solicitante", **extra):
    datos = {"titular": "Sofía Prueba Ejemplo", "banco": "Banco de prueba", "clabe": clabe or _clabe(), **extra}
    return como(usuario).put(f"/api/contratos/mio/{solicitud_id}/datos-bancarios", data=datos)


# Tres personas con puntajes 75, 55 y 30 (40 000, 80 000 y 40 000 pesos) y 60 000 pesos de presupuesto: la primera se aprueba y las
# otras dos quedan en la lista de espera, en ese orden.
ESPECIFICACIONES = (("solicitante", 5, VIABILIDAD_CICLO), ("solicitante3", 10, {"zona_prioritaria": True}),
                    ("solicitante4", 5, {}))


def _con_lista_de_espera(como, pdf, presupuesto="60000", especificaciones=ESPECIFICACIONES):
    """Acta emitida con lista de espera. El corte es solo por presupuesto (sin máximo de cupos):
    con 60 000 pesos solo cabe la primera; con presupuestos mayores, el comité deja a la última en la
    lista de espera por decisión propia. Devuelve `(publicacion_id, [solicitud_id, ...])`."""
    from app.nucleo.tiempo import fecha_hoy
    from pruebas.ayudas import hasta_propuesta_enviada, registrar_votos
    publicacion_id, ids = hasta_propuesta_enviada(
        como, pdf, programa=CC, especificaciones=especificaciones,
        priorizacion={**PRIORIZACION_CICLO, "presupuesto_total": presupuesto})
    secretaria = como("direccion.general")
    acuerdos = []
    if len(ids) == 3 and int(presupuesto) > 60000:
        acuerdos = [{"solicitud_id": ids[2], "decision": "lista_espera", "motivo": "Decisión del comité."}]
    r = secretaria.put(f"/api/comite/convocatorias/{publicacion_id}/acuerdos",
                       json={"fecha_sesion": fecha_hoy().isoformat(), "acuerdos": acuerdos})
    assert r.status_code == 200, r.text
    registrar_votos(como, publicacion_id)
    r = secretaria.post(f"/api/comite/convocatorias/{publicacion_id}/acta/emitir")
    assert r.status_code == 200, r.text
    return publicacion_id, ids


def _incorporar(como, baja_id, usuario="direccion.general", candidata_id=None, motivo="Acuerdo del Comité."):
    """El Comité decide a quién incorporar: por omisión, la que el sistema sugiere como primera que cabe."""
    if candidata_id is None:
        candidata_id = como(usuario).get(f"/api/sustituciones/bajas/{baja_id}").json()["sugerida_id"]
    return como(usuario).post(f"/api/sustituciones/bajas/{baja_id}", json={"candidata_id": candidata_id, "motivo": motivo})


def _firmar(como, pdf, solicitud_id, usuario="solicitante"):
    contrato_id = contrato_hasta_liberado(como, solicitud_id)
    assert como(usuario).post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf)).status_code == 200
    assert como("delegacion.toluca").post(f"/api/contratos/{contrato_id}/validar-firma",
                                          json={"aceptar": True}).status_code == 200
    return contrato_id


def _publicar(como, publicacion_id):
    r = como("direccion.restauracion").post(f"/api/resultados/convocatorias/{publicacion_id}/publicar",
                                            json={"listados": None})
    assert r.status_code == 200, r.text


# ---------- HU-19 ----------
def test_digito_verificador_de_la_clabe():
    """HU-19-CA-2. Pesos 3, 7, 1: CLABEs reales de ejemplo válidas, y las alteradas, no."""
    assert clabe_valida("002010077777777771") and clabe_valida("032180000118359719")
    assert not clabe_valida("002010077777777772")
    assert not clabe_valida("00201007777777777") and not clabe_valida("00201007777777777X")
    assert enmascarar("032180000118359719") == "**************9719"


def test_hu19_ca1_con_contrato_firmado_la_clabe_queda_asociada_y_ca3_se_enmascara(como, pdf_valido):
    """HU-19-CA-1 y HU-19-CA-3. Con el contrato firmado una CLABE válida queda asociada y se muestra enmascarada."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    clabe = _clabe()
    r = _guardar_clabe(como, solicitud_id, clabe, caratula=None)
    assert r.status_code == 200, r.text
    cuenta = r.json()["cuenta"]
    assert cuenta["clabe"] == "*" * 14 + clabe[-4:] and clabe not in r.text
    assert cuenta["tiene_caratula"] is False
    r = como("solicitante").get(f"/api/contratos/mio/{solicitud_id}/datos-bancarios")
    assert r.json()["editable"] is True and clabe not in r.text
    # Con la carátula (mockup HU-19: estado de cuenta) y corrigiendo los datos.
    r = como("solicitante").put(f"/api/contratos/mio/{solicitud_id}/datos-bancarios",
                                data={"titular": "Otra Titular", "banco": "Otro banco", "clabe": clabe},
                                files={"caratula": ("caratula.pdf", io.BytesIO(pdf_valido), "application/pdf")})
    assert r.status_code == 200 and r.json()["cuenta"]["titular"] == "Otra Titular"
    assert r.json()["cuenta"]["tiene_caratula"] is True


def test_hu19_ca1_solo_con_contrato_firmado(como, pdf_valido):
    """HU-19-CA-1. Sin contrato firmado no se registra la CLABE (409)."""
    from pruebas.ayudas import hasta_aprobada
    _, solicitud_id = hasta_aprobada(como, pdf_valido, CC, 5)
    assert _guardar_clabe(como, solicitud_id).status_code == 409
    contrato_hasta_liberado(como, solicitud_id)
    assert _guardar_clabe(como, solicitud_id).status_code == 409  # liberado, todavía sin firma validada


@pytest.mark.parametrize("clabe", ["", "1234567890123456", "0121800001183597100", "01218000011835971X",
                                   "012180000118359710"])
def test_hu19_ca2_una_clabe_invalida_se_rechaza(como, pdf_valido, clabe, monkeypatch):
    """HU-19-CA-2. Una CLABE que no tiene 18 dígitos (o con dígito verificador incorrecto) se rechaza."""
    monkeypatch.setattr(obtener_configuracion(), "validar_clabe", True)
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    assert _clabe() != "012180000118359710"
    r = _guardar_clabe(como, solicitud_id, clabe or " ")
    assert r.status_code == 422 and any(c["campo"] == "clabe" for c in r.json()["campos"])
    assert como("solicitante").get(f"/api/contratos/mio/{solicitud_id}/datos-bancarios").json()["cuenta"] is None


def test_hu19_titular_y_banco_son_obligatorios_y_solo_la_duena_captura(como, pdf_valido, monkeypatch):
    """HU-19-CA-4. Titular y banco obligatorios; solo la dueña de la solicitud captura (403 a los demás)."""
    monkeypatch.setattr(obtener_configuracion(), "validar_clabe", True)
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    r = _guardar_clabe(como, solicitud_id, titular="", banco="")
    assert r.status_code == 422 and {c["campo"] for c in r.json()["campos"]} == {"titular", "banco"}
    assert _guardar_clabe(como, solicitud_id, usuario="solicitante2").status_code == 403
    for usuario in ("finanzas", "delegacion.toluca", "direccion.general", "unidad.juridica"):
        assert _guardar_clabe(como, solicitud_id, usuario=usuario).status_code == 403


def test_hu19_se_corrige_hasta_que_exista_un_pago_por_deposito(como, pdf_valido):
    """HU-19-CA-5. La CLABE se corrige mientras no haya un pago por depósito; el depósito sin CLABE da 409 (HU-24)."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    apoyo = calcular_apoyo(como, solicitud_id)
    sp = como("direccion.restauracion").post(f"/api/pagos/ministraciones/{apoyo['ministraciones'][0]['id']}/solicitar").json()
    pago = {"fecha": fecha_hoy().isoformat(), "monto": sp["monto"], "medio": "deposito", "referencia": "SPEI-1"}
    ruta = f"/api/pagos/solicitudes/{sp['id']}/pagar"
    assert como("finanzas").post(ruta, json=pago).status_code == 409  # sin CLABE
    assert _guardar_clabe(como, solicitud_id).status_code == 200
    assert _guardar_clabe(como, solicitud_id, _clabe("00201007777777777")).status_code == 200  # corrige
    detalle = como("finanzas").get(f"/api/pagos/solicitudes/{sp['id']}").json()
    assert detalle["cuenta"]["clabe"].startswith("*") and detalle["pago"] is None
    r = como("finanzas").post(ruta, json=pago)
    assert r.status_code == 200 and r.json()["pago"]["medio"] == "deposito", r.text
    assert _guardar_clabe(como, solicitud_id).status_code == 409  # ya hay un pago por depósito
    assert como("solicitante").get(f"/api/contratos/mio/{solicitud_id}/datos-bancarios").json()["editable"] is False


def test_hu19_cambiar_la_cuenta_deja_una_minuta_en_el_expediente(como, pdf_valido):
    """HU-19-CA-3 y pedido del equipo. El primer registro no lleva minuta; cada cambio de cuenta sí."""
    from sqlalchemy import func, select
    from app.servicios.expedientes.modelos import Expediente, ExpedienteDocumento
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)

    def minutas():
        sesion = base_datos.nueva_sesion()
        try:
            return sesion.scalar(select(func.count()).select_from(ExpedienteDocumento).join(
                Expediente, Expediente.id == ExpedienteDocumento.expediente_id).where(
                Expediente.solicitud_id == solicitud_id, ExpedienteDocumento.tipo == "minuta_cambio_cuenta"))
        finally:
            sesion.close()

    assert _guardar_clabe(como, solicitud_id).status_code == 200 and minutas() == 0
    assert _guardar_clabe(como, solicitud_id).status_code == 200 and minutas() == 0  # los mismos datos
    assert _guardar_clabe(como, solicitud_id, _clabe("00201007777777777")).status_code == 200 and minutas() == 1


# ---------- HU-25 ----------
def _posible_incumplimiento(como, pdf, programa=CC, hectareas=5):
    _, solicitud_id, _ = hasta_contratada(como, pdf, programa, hectareas)
    apoyo = calcular_apoyo(como, solicitud_id)
    for m in apoyo["ministraciones"]:
        if m["condicion"] == "firma_contrato":
            solicitar_y_pagar(como, m["id"], "CH-FIRMA")
    if programa == CC:
        entregar_informe(como, pdf, solicitud_id)
    r = verificar_en_campo(como, solicitud_id, porcentaje="40")
    assert r.status_code == 201 and r.json()["cumple"] is False
    assert _estado(como, solicitud_id) == "posible_incumplimiento"
    return solicitud_id, apoyo


def test_hu25_ca1_registrar_incumplimiento_con_evidencia_suspende_y_detiene_el_pago(como, pdf_valido):
    """HU-25-CA-1. Con una verificación «no cumple», Jurídica registra la incidencia y el pago queda detenido."""
    solicitud_id, apoyo = _posible_incumplimiento(como, pdf_valido, PS)
    juridica = como("unidad.juridica")
    bandeja = juridica.get("/api/incidencias").json()
    assert bandeja["casos"][0]["solicitud_id"] == solicitud_id  # primero los posibles incumplimientos
    assert bandeja["casos"][0]["verificacion"]["cumple"] is False
    ultima = apoyo["ministraciones"][-1]
    r = _incidencia(como, solicitud_id, "suspension", causa="cumplimiento_menor_al_minimo")
    assert r.status_code == 201, r.text
    incidencia = r.json()["incidencias"][0]
    assert incidencia["accion"] == "suspension" and incidencia["evidencias"] == 1
    assert _estado(como, solicitud_id) == "suspendida"
    # El pago queda detenido: no se puede solicitar.
    assert como("direccion.restauracion").post(f"/api/pagos/ministraciones/{ultima['id']}/solicitar").status_code == 409
    # Una suspensión se levanta con motivo; vuelve a `contratada` (se debe verificar de nuevo).
    assert juridica.post(f"/api/incidencias/{incidencia['id']}/levantar", json={"motivo": " "}).status_code == 422
    assert como("direccion.general").post(f"/api/incidencias/{incidencia['id']}/levantar",
                                          json={"motivo": "Subsanó"}).status_code == 403
    assert juridica.post(f"/api/incidencias/{incidencia['id']}/levantar", json={"motivo": "Subsanó"}).status_code == 200
    assert _estado(como, solicitud_id) == "contratada"
    assert juridica.post(f"/api/incidencias/{incidencia['id']}/levantar", json={"motivo": "otra vez"}).status_code == 409


def test_hu25_ca2_la_evidencia_es_obligatoria(como, pdf_valido):
    """HU-25-CA-2. Sin evidencia no se registra la incidencia (422) y la solicitud no cambia."""
    solicitud_id, _ = _posible_incumplimiento(como, pdf_valido, PS)
    r = _incidencia(como, solicitud_id, "baja", evidencias=False)
    assert r.status_code == 422 and any(c["campo"] == "evidencias" for c in r.json()["campos"])
    assert _estado(como, solicitud_id) == "posible_incumplimiento"


def test_hu25_ca2_evidencia_de_uno_a_tres_archivos(como, pdf_valido):
    """HU-25-CA-2 (corrección del equipo). La evidencia va en 3 ranuras: con 4 archivos se rechaza (422)."""
    solicitud_id, _ = _posible_incumplimiento(como, pdf_valido, PS)
    cuatro = [("evidencias", (f"e{i}.png", io.BytesIO(FOTO), "image/png")) for i in range(4)]
    r = como("unidad.juridica").post(f"/api/incidencias/solicitudes/{solicitud_id}", data={
        "causa": "otra", "fecha_deteccion": fecha_hoy().isoformat(), "descripcion": "No cumplió lo pactado.",
        "accion": "baja"}, files=cuatro)
    assert r.status_code == 422 and any(c["campo"] == "evidencias" for c in r.json()["campos"])
    assert _estado(como, solicitud_id) == "posible_incumplimiento"


def test_hu25_ca3_la_baja_cancela_lo_no_pagado_y_agrega_a_la_persona_a_incumplidos(como, pdf_valido):
    """HU-25-CA-3. Una baja cancela las ministraciones no pagadas y alimenta el catálogo de incumplidos."""
    from sqlalchemy import select
    from app.servicios.apoyos.modelos import Ministracion
    from app.servicios.juridico.modelos import PersonaIncumplida
    solicitud_id, apoyo = _posible_incumplimiento(como, pdf_valido, PS)
    pagos_antes = como("finanzas").get("/api/pagos").json()
    assert _incidencia(como, solicitud_id, "baja", causa="cumplimiento_menor_al_minimo").status_code == 201
    assert _estado(como, solicitud_id) == "baja"
    sesion = base_datos.nueva_sesion()
    try:
        estados = {m.numero: m.estado for m in sesion.scalars(select(Ministracion))}
        assert estados == {1: "pagada", 2: "cancelada"}
        incumplida = sesion.scalar(select(PersonaIncumplida).where(PersonaIncumplida.tipo == "incumplimiento"))
        assert incumplida is not None and incumplida.vigente and incumplida.identificador == "AAAA000000HDFBBB01"
    finally:
        sesion.close()
    assert pagos_antes is not None
    # Una baja ya es final: no admite otra incidencia.
    assert _incidencia(como, solicitud_id, "baja").status_code == 409


def test_hu25_la_baja_con_pagos_hechos_avisa_que_reintegre_en_10_dias(como, pdf_valido):
    """Una baja con ministraciones pagadas avisa a la persona que reintegre lo recibido en 10 días naturales."""
    from datetime import timedelta
    from app.nucleo.tiempo import fecha_hoy
    solicitud_id, _ = _posible_incumplimiento(como, pdf_valido, PS)
    assert como("unidad.juridica").get(f"/api/incidencias/solicitudes/{solicitud_id}").json()["reintegro"] is None
    assert _incidencia(como, solicitud_id, "baja", causa="cumplimiento_menor_al_minimo").status_code == 201
    reintegro = como("unidad.juridica").get(f"/api/incidencias/solicitudes/{solicitud_id}").json()["reintegro"]
    limite = fecha_hoy() + timedelta(days=10)
    assert reintegro["dias"] == 10 and reintegro["fecha_limite"] == limite.isoformat() and not reintegro["vencido"]
    assert float(reintegro["monto"]) > 0 and limite.strftime("%d/%m/%Y") in reintegro["aviso"]
    resultado = como("solicitante").get(f"/api/solicitudes/resultado?folio={_folio(como, solicitud_id)}").json()
    assert resultado["reintegro"]["aviso"] == reintegro["aviso"]


def test_hu25_roles_y_estados(como, pdf_valido):
    """HU-25-CA-4. Solo la Unidad Jurídica registra; ve la bandeja la Dirección; una solicitud no contratada, no."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    for usuario in ("direccion.general", "direccion.restauracion", "finanzas", "delegacion.toluca", "solicitante"):
        assert _incidencia(como, solicitud_id, usuario=usuario).status_code == 403
    for usuario in ("solicitante", "finanzas", "delegacion.toluca"):
        assert como(usuario).get("/api/incidencias").status_code == 403
    assert como("direccion.general").get("/api/incidencias").status_code == 200
    r = _incidencia(como, solicitud_id, "otra_cosa")
    assert r.status_code == 422 and any(c["campo"] == "accion" for c in r.json()["campos"])
    assert como("unidad.juridica").post(f"/api/incidencias/solicitudes/{solicitud_id}", data={
        "causa": "otra", "fecha_deteccion": (fecha_hoy() + timedelta(days=1)).isoformat(), "descripcion": "x",
        "accion": "baja"}, files=_evidencia()).status_code == 422  # fecha futura
    assert _incidencia(como, solicitud_id, "suspension", causa="documentacion_falsa").status_code == 201
    assert _incidencia(como, solicitud_id, "suspension").status_code == 422  # ya suspendida: solo cabe la baja
    assert _incidencia(como, solicitud_id, "baja").status_code == 201


def test_hu25_con_pago_detenido_tampoco_se_paga_lo_ya_solicitado(como, pdf_valido):
    """HU-25-CA-5. Mientras haya una incidencia, una solicitud de pago ya generada no se puede pagar."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    apoyo = calcular_apoyo(como, solicitud_id)
    sp = como("direccion.restauracion").post(f"/api/pagos/ministraciones/{apoyo['ministraciones'][0]['id']}/solicitar").json()
    assert _incidencia(como, solicitud_id, "suspension").status_code == 201
    pago = {"fecha": fecha_hoy().isoformat(), "monto": sp["monto"], "medio": "cheque", "referencia": "CH-1"}
    assert como("finanzas").post(f"/api/pagos/solicitudes/{sp['id']}/pagar", json=pago).status_code == 409


def test_hu25_una_suspension_sin_resolver_bloquea_el_cierre(como, pdf_valido):
    """HU-26-CA-2 con HU-25. Un caso suspendido bloquea el cierre hasta que se levante o se dé de baja."""
    publicacion_id, ids = _con_lista_de_espera(como, pdf_valido)
    _firmar(como, pdf_valido, ids[0])
    assert _incidencia(como, ids[0], "suspension").status_code == 201
    assert como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar").status_code == 409
    assert _incidencia(como, ids[0], "baja").status_code == 201
    assert como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar").status_code == 200


# ---------- HU-35 ----------
def test_hu35_ca1_la_sustituta_sale_de_la_lista_de_espera_y_recibe_contrato(como, pdf_valido):
    """HU-35-CA-1. Con una baja, la primera candidata de la lista de espera cuyo monto cabe pasa a aprobada."""
    publicacion_id, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="60000")
    primera, grande, chica = ids
    assert [_estado(como, i, u) for i, u in zip(ids, ("solicitante", "solicitante3", "solicitante4"))] == [
        "aprobada", "lista_espera", "lista_espera"]
    _firmar(como, pdf_valido, primera)
    assert _incidencia(como, primera, "baja", causa="no_firmo_en_plazo").status_code == 201
    direccion = como("direccion.general")
    bandeja = direccion.get("/api/sustituciones").json()
    assert [b["solicitud_id"] for b in bandeja["pendientes"]] == [primera] and bandeja["aplicadas"] == []
    assert bandeja["pendientes"][0]["monto_liberado"] == "40000.00" and bandeja["pendientes"][0]["con_cabida"] == 1
    contexto = direccion.get(f"/api/sustituciones/bajas/{primera}").json()
    assert contexto["baja"]["monto_liberado"] == "40000.00" and contexto["convocatoria"]["presupuesto_libre"] == "60000.00"
    # La primera de la lista (80 000) no cabe en los 60 000 libres: se sigue con la siguiente y queda registrado.
    assert [(c["solicitud_id"], c["cabe"]) for c in contexto["candidatas"]] == [(grande, False), (chica, True)]
    assert contexto["sugerida_id"] == chica
    r = _incorporar(como, primera)
    assert r.status_code == 201, r.text
    sustitucion = r.json()["sustitucion"]
    assert sustitucion["sustituta_solicitud_id"] == chica and sustitucion["monto_aprobado"] == "40000.00"
    assert [o["motivo"] for o in sustitucion["omitidas"]] == ["No cabe en el presupuesto liberado"]
    assert _estado(como, chica, "solicitante4") == "aprobada"
    # Entra al flujo de contrato con el monto de la sustitución (el acta del comité no se edita).
    r = como("direccion.restauracion").post(f"/api/contratos/solicitudes/{chica}", json={})
    assert r.status_code == 201 and r.json()["monto_total"] == "40000.00", r.text
    assert _incorporar(como, primera, candidata_id=chica).status_code == 409  # una sola vez
    assert direccion.get("/api/sustituciones").json()["pendientes"] == []


def test_hu35_ca2_sin_candidatos_responde_que_no_hay(como, pdf_valido):
    """HU-35-CA-2. Sin personas en la lista de espera responde «no hay candidatos en la lista de espera»."""
    publicacion_id, ids = hasta_acta(como, pdf_valido, programa=CC, priorizacion=PRIORIZACION_CICLO,
                                     especificaciones=(("solicitante", 5, VIABILIDAD_CICLO),))
    _firmar(como, pdf_valido, ids[0])
    assert _incidencia(como, ids[0], "baja").status_code == 201
    r = _incorporar(como, ids[0])
    assert r.status_code == 409 and "no hay candidatos en la lista de espera" in r.json()["mensaje"].lower()


def test_hu35_elegir_otra_candidata_exige_motivo_y_que_quepa(como, pdf_valido):
    """HU-35-CA-3. Se puede elegir otra candidata que quepa, con motivo; una que no cabe, no."""
    _, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="100000")
    primera, grande, chica = ids
    _firmar(como, pdf_valido, primera)
    assert _incidencia(como, primera, "baja").status_code == 201
    direccion = como("direccion.restauracion")
    contexto = direccion.get(f"/api/sustituciones/bajas/{primera}").json()
    assert [c["cabe"] for c in contexto["candidatas"]] == [True, True] and contexto["sugerida_id"] == grande
    assert direccion.post(f"/api/sustituciones/bajas/{primera}", json={"candidata_id": chica}).status_code == 422
    assert direccion.post(f"/api/sustituciones/bajas/{primera}", json={"candidata_id": 999999}).status_code == 409
    assert direccion.post(f"/api/sustituciones/bajas/{primera}",
                          json={"candidata_id": primera, "motivo": "x"}).status_code == 409  # no es de la lista
    r = direccion.post(f"/api/sustituciones/bajas/{primera}", json={"candidata_id": chica, "motivo": "Zona prioritaria."})
    assert r.status_code == 201, r.text
    assert r.json()["sustitucion"]["sustituta_solicitud_id"] == chica
    assert r.json()["sustitucion"]["omitidas"] == [{"folio": _folio(como, grande, "solicitante3"), "orden": 1,
                                                    "motivo": "No elegida"}]
    assert _estado(como, grande, "solicitante3") == "lista_espera"  # la que no se eligió sigue esperando


def test_hu35_una_baja_por_plazo_vencido_tambien_se_sustituye(como, pdf_valido):
    """HU-35-CA-4. La baja por plazo de firma vencido (HU-18) libera el recurso igual que la de HU-25."""
    from app.servicios.contratos import servicio
    _, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="100000")
    contrato_id = contrato_hasta_liberado(como, ids[0])
    limite = date.fromisoformat(como("direccion.general").get(f"/api/contratos/{contrato_id}").json()["fecha_limite_firma"])
    sesion = base_datos.nueva_sesion()
    servicio.vencer(sesion, hoy=limite + timedelta(days=1))
    sesion.commit()
    sesion.close()
    assert _estado(como, ids[0]) == "baja"
    contexto = como("direccion.general").get(f"/api/sustituciones/bajas/{ids[0]}").json()
    assert contexto["baja"]["motivo"] == "No firmó el contrato dentro del plazo."
    assert _incorporar(como, ids[0]).status_code == 201


def test_hu35_roles_y_estados(como, pdf_valido):
    """HU-35-CA-5. Solo la Dirección sustituye; una solicitud que no está en baja no se sustituye."""
    _, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="100000")
    assert como("direccion.general").post(f"/api/sustituciones/bajas/{ids[0]}", json={}).status_code == 409
    assert como("direccion.general").get(f"/api/sustituciones/bajas/{ids[0]}").status_code == 409
    _firmar(como, pdf_valido, ids[0])
    assert _incidencia(como, ids[0], "baja").status_code == 201
    for usuario in ("unidad.juridica", "finanzas", "delegacion.toluca", "solicitante"):
        assert como(usuario).post(f"/api/sustituciones/bajas/{ids[0]}", json={}).status_code == 403
        assert como(usuario).get("/api/sustituciones").status_code == 403


def test_hu35_los_resultados_ya_publicados_no_se_editan_y_el_cierre_cuenta_la_sustitucion(como, pdf_valido):
    """HU-35-CA-6. La sustitución no toca lo publicado (HU-16-CA-5); el cierre la cuenta."""
    publicacion_id, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="100000")
    _publicar(como, publicacion_id)
    url = f"/api/resultados/convocatorias/{publicacion_id}"
    antes = como("direccion.restauracion").get(url)
    assert antes.status_code == 200, antes.text
    _firmar(como, pdf_valido, ids[0])
    assert _incidencia(como, ids[0], "baja").status_code == 201
    assert _incorporar(como, ids[0]).status_code == 201
    assert como("direccion.restauracion").get(url).json() == antes.json()
    cierre = como("direccion.general").get(f"/api/cierre/convocatorias/{publicacion_id}").json()
    assert cierre["resumen"]["sustituciones"] == 1 and cierre["resumen"]["bajas"] == 1


# ---------- HU-28 ----------
def _consultar(como, folio, usuario="solicitante"):
    return como(usuario).get("/api/solicitudes/resultado", params={"folio": folio})


def test_hu28_ca2_un_folio_ajeno_responde_igual_que_uno_inexistente(como, pdf_valido):
    """HU-28-CA-2. Un folio ajeno responde exactamente igual que uno inexistente."""
    publicacion_id, ids = _con_lista_de_espera(como, pdf_valido)
    ajeno = _consultar(como, _folio(como, ids[1], "solicitante3"))
    inexistente = _consultar(como, "CC2099-99")
    vacio = _consultar(como, "")
    assert ajeno.status_code == inexistente.status_code == vacio.status_code == 404
    assert ajeno.json() == inexistente.json() == vacio.json()
    assert ajeno.json()["mensaje"] == MENSAJE_NO_ENCONTRADO
    assert _consultar(como, _folio(como, ids[0])).status_code == 200


def test_hu28_ca1_antes_de_publicar_solo_estado_e_hitos(como, pdf_valido):
    """HU-28-CA-1. Antes de publicar los resultados se ven el estado y los hitos, sin puntaje ni posición."""
    publicacion_id, ids = _con_lista_de_espera(como, pdf_valido)
    for solicitud_id, usuario in zip(ids, ("solicitante", "solicitante3", "solicitante4")):
        r = _consultar(como, _folio(como, solicitud_id, usuario), usuario)
        assert r.status_code == 200, r.text
        datos = r.json()
        assert datos["resultados_publicados"] is False
        assert datos["estado_texto"] == "En evaluación del comité"  # no se adelanta lo que resolvió el comité
        assert datos["estado"] in ("aprobada", "lista_espera")
        assert [h["alcanzado"] for h in datos["hitos"]] == [True, True, True]
        for clave in ("puntaje", "resultado", "contrato", "pagos", "sustitucion"):
            assert clave not in datos
        assert datos["siguiente_paso"] == "Espera la publicación de los resultados de la convocatoria."


def test_hu28_ca1_despues_de_publicar_resultado_puntaje_y_siguientes_pasos(como, pdf_valido):
    """HU-28-CA-1. Publicados los resultados se ve el resultado con su motivo, el puntaje y el siguiente paso."""
    publicacion_id, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="100000")
    _publicar(como, publicacion_id)
    folio = _folio(como, ids[0])
    datos = _consultar(como, folio).json()
    assert datos["resultado"]["clave"] == "aprobada" and datos["puntaje"]["total"] == 75
    assert datos["puntaje"]["desglose"] and datos["contrato"] is None and datos["pagos"] == []
    assert datos["siguiente_paso"] == "Espera la elaboración y revisión de tu contrato."
    # Lista de espera con su lugar.
    espera = _consultar(como, _folio(como, ids[1], "solicitante3"), "solicitante3").json()
    assert espera["resultado"]["clave"] == "lista_espera" and espera["resultado"]["lugar_lista_espera"] == 1
    assert espera["siguiente_paso"] == "Espera un lugar: eres la número 1 de la lista de espera."
    # El siguiente paso avanza con el ciclo: firmar → CLABE → informe (CC) → verificación.
    contrato_id = contrato_hasta_liberado(como, ids[0])
    paso = _consultar(como, folio).json()["siguiente_paso"]
    assert paso.startswith("Firma tu contrato y súbelo en PDF antes del")
    como("solicitante").post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf_valido))
    assert "validación" in _consultar(como, folio).json()["siguiente_paso"]
    como("delegacion.toluca").post(f"/api/contratos/{contrato_id}/validar-firma", json={"aceptar": True})
    datos = _consultar(como, folio).json()
    assert datos["siguiente_paso"] == "Registra tu CLABE para poder recibir el apoyo por depósito."
    assert datos["contrato"]["estado"] == "firmado"
    assert _guardar_clabe(como, ids[0]).status_code == 200
    datos = _consultar(como, folio).json()
    assert datos["siguiente_paso"] == "Entrega tu informe final con evidencias."
    assert datos["cuenta"]["clabe"].startswith("*") and _clabe() not in str(datos)
    calcular_apoyo(como, ids[0])
    entregar_informe(como, pdf_valido, ids[0])
    assert "verificación en campo" in _consultar(como, folio).json()["siguiente_paso"]


def test_hu28_la_sustitucion_se_ve_en_la_consulta(como, pdf_valido):
    """HU-28-CA-3. La sustituta ve que pasó a aprobada por sustitución; quien causó baja ve su estado."""
    publicacion_id, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="100000")
    _publicar(como, publicacion_id)
    _firmar(como, pdf_valido, ids[0])
    _incidencia(como, ids[0], "baja")
    assert _incorporar(como, ids[0]).status_code == 201
    baja = _consultar(como, _folio(como, ids[0])).json()
    assert baja["estado"] == "baja" and "asignó a otra persona" in baja["sustitucion"]
    sustituta = _consultar(como, _folio(como, ids[1], "solicitante3"), "solicitante3").json()
    assert sustituta["estado"] == "aprobada" and "sustitución" in sustituta["sustitucion"]
    assert sustituta["resultado"]["clave"] == "lista_espera"  # lo publicado no cambia


def test_hu28_solo_la_persona_solicitante_consulta(como, pdf_valido):
    """HU-28-CA-4. La consulta es de la persona solicitante con sesión; los demás roles reciben 403."""
    _, ids = _con_lista_de_espera(como, pdf_valido)
    folio = _folio(como, ids[0])
    for usuario in ("direccion.general", "finanzas", "delegacion.toluca", "unidad.juridica"):
        assert _consultar(como, folio, usuario).status_code == 403
    assert como("solicitante").get("/api/solicitudes/resultado").status_code == 404  # sin folio
    assert _consultar(como, folio.lower()).status_code == 200  # el folio no distingue mayúsculas


def test_hu35_el_sistema_no_elige_a_quien_reemplaza_lo_decide_el_comite(como, pdf_valido):
    """HU-35 (2026-12-13): sin candidata y sin la decisión del Comité no se aplica la sustitución."""
    _, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="60000")
    _firmar(como, pdf_valido, ids[0])
    assert _incidencia(como, ids[0], "baja").status_code == 201
    direccion = como("direccion.general")
    assert direccion.post(f"/api/sustituciones/bajas/{ids[0]}", json={}).status_code == 422
    assert direccion.post(f"/api/sustituciones/bajas/{ids[0]}", json={"candidata_id": ids[2]}).status_code == 422
    assert _incorporar(como, ids[0], candidata_id=ids[2]).status_code == 201


def test_hu25_la_bandeja_de_incumplimientos_se_filtra_por_programa(como, pdf_valido):
    """HU-25 (2026-12-13): Unidad Jurídica filtra a las personas beneficiarias por programa."""
    _, ids = _con_lista_de_espera(como, pdf_valido, presupuesto="60000")
    _firmar(como, pdf_valido, ids[0])
    juridica = como("unidad.juridica")
    todos = juridica.get("/api/incidencias").json()["casos"]
    assert ids[0] in [c["solicitud_id"] for c in todos]
    assert ids[0] in [c["solicitud_id"] for c in juridica.get("/api/incidencias?programa=capturando_carbono").json()["casos"]]
    assert juridica.get("/api/incidencias?programa=plantaciones_sustentables").json()["casos"] == []


def test_hu35_el_presupuesto_libre_usa_el_monto_autorizado_por_el_comite(como, pdf_valido):
    """Corte (2026-12-13): con un monto autorizado mayor al publicado, el dinero libre de una baja se calcula con él."""
    from pruebas.ayudas import hasta_propuesta_enviada, registrar_votos
    from app.nucleo.tiempo import fecha_hoy
    publicacion_id, ids = hasta_propuesta_enviada(
        como, pdf_valido, programa=CC, especificaciones=ESPECIFICACIONES,
        priorizacion={**PRIORIZACION_CICLO, "presupuesto_total": "60000"})
    secretaria = como("direccion.general")
    assert secretaria.put(f"/api/comite/convocatorias/{publicacion_id}/corte", json={"monto_autorizado": 100000}).status_code == 200
    assert secretaria.put(f"/api/comite/convocatorias/{publicacion_id}/acuerdos", json={
        "fecha_sesion": fecha_hoy().isoformat(), "acuerdos": []}).status_code == 200
    registrar_votos(como, publicacion_id)
    assert secretaria.post(f"/api/comite/convocatorias/{publicacion_id}/acta/emitir").status_code == 200
    _firmar(como, pdf_valido, ids[0])
    assert _incidencia(como, ids[0], "baja").status_code == 201
    contexto = secretaria.get(f"/api/sustituciones/bajas/{ids[0]}").json()
    # 100 000 autorizados - 40 000 de la tercera (que sí cupo) = 60 000; con el publicado (60 000) serían 20 000
    assert contexto["convocatoria"]["presupuesto_libre"] == "60000.00"
