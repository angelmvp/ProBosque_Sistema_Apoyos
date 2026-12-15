"""Ciclo de vida completo de la solicitud (3 programas completos, entrega 1): de la aprobación a `concluida`.

Cada historia encadena sesiones con los roles reales y trae un 403 para el rol equivocado.
HU-17 a HU-24 y HU-26: CA-1 y CA-2 son los del backlog; del CA-3 en adelante, los del plan.
"""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.nucleo import base_datos
from app.nucleo.tiempo import fecha_hoy
from pruebas.ayudas import (
    FOTO, _pdf, calcular_apoyo, contrato_hasta_liberado, entregar_informe, hasta_aprobada, hasta_contratada,
    hasta_factible, hasta_pagada, marcar_actividades, hasta_verificada, solicitar_y_pagar, verificar_en_campo,
)

CC, PS, RHF = "capturando_carbono", "plantaciones_sustentables", "restauracion_hidrologico_forestal"
TARIFA = Decimal("8000")


def _estado(como, solicitud_id, usuario="solicitante"):
    return como(usuario).get(f"/api/solicitudes/{solicitud_id}").json()["estado"]


def _sesion():
    return base_datos.nueva_sesion()


# ---------- punta a punta por programa ----------
@pytest.mark.parametrize("programa,hectareas,ministraciones", [
    (CC, 5, [("verificacion", "100.00")]),
    (CC, 8, [("firma_contrato", "70.00"), ("verificacion", "30.00")]),
    (PS, 5, [("firma_contrato", "70.00"), ("verificacion", "30.00")]),
    (RHF, 5, [("firma_contrato", "70.00"), ("verificacion", "30.00")]),
])
def test_ciclo_de_vida_completo_hasta_concluida(como, pdf_valido, programa, hectareas, ministraciones):
    """HU-17 a HU-26 encadenadas: contrato → firma → apoyo → pagos → verificación → cierre → concluida."""
    publicacion_id, solicitud_id = hasta_aprobada(como, pdf_valido, programa, hectareas)
    assert _estado(como, solicitud_id) == "aprobada"

    # HU-17 / HU-18: contrato y firma (403 para el rol equivocado en cada paso).
    contrato_id = contrato_hasta_liberado(como, solicitud_id, observar_primero=True)
    assert como("unidad.juridica").post(f"/api/contratos/solicitudes/{solicitud_id}",
                                        json={}).status_code == 403
    assert como("solicitante").post(f"/api/contratos/{contrato_id}/liberar").status_code == 403
    assert como("solicitante2").post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf_valido)).status_code == 403
    assert como("solicitante").post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf_valido)).status_code == 200
    assert como("solicitante").post(f"/api/contratos/{contrato_id}/validar-firma",
                                    json={"aceptar": True}).status_code == 403
    assert como("delegacion.toluca").post(f"/api/contratos/{contrato_id}/validar-firma",
                                          json={"aceptar": True}).status_code == 200
    assert _estado(como, solicitud_id) == "contratada"

    # HU-22: apoyo y calendario por programa (Finanzas; otro rol recibe 403).
    assert como("direccion.general").post(f"/api/apoyos/solicitudes/{solicitud_id}").status_code == 403
    apoyo = calcular_apoyo(como, solicitud_id)
    assert Decimal(apoyo["monto_total"]) == Decimal(hectareas) * TARIFA
    assert [(m["condicion"], m["porcentaje"]) for m in apoyo["ministraciones"]] == ministraciones
    assert sum(Decimal(m["monto"]) for m in apoyo["ministraciones"]) == Decimal(apoyo["monto_total"])

    # HU-23 / HU-24: 1.ª ministración (PS, RHF y CC de más de 5 ha) con cheque.
    primera = apoyo["ministraciones"][0]
    if primera["condicion"] == "firma_contrato":
        assert como("solicitante").post(f"/api/pagos/ministraciones/{primera['id']}/solicitar").status_code == 403
        r = como("direccion.restauracion").post(f"/api/pagos/ministraciones/{primera['id']}/solicitar")
        assert r.status_code == 201, r.text
        sp = r.json()
        pago = {"fecha": fecha_hoy().isoformat(), "monto": sp["monto"], "medio": "cheque", "referencia": "CH-1"}
        assert como("direccion.general").post(f"/api/pagos/solicitudes/{sp['id']}/pagar", json=pago).status_code == 403
        r = como("finanzas").post(f"/api/pagos/solicitudes/{sp['id']}/pagar", json=pago)
        assert r.status_code == 200, r.text
        assert _estado(como, solicitud_id) == "contratada"  # pago parcial: sigue contratada
    else:
        # CC con 5 ha o menos: no hay pago al firmar; la única ministración exige la verificación.
        assert como("direccion.restauracion").post(
            f"/api/pagos/ministraciones/{primera['id']}/solicitar").status_code == 409

    # HU-20 (solo CC) → HU-21.
    if programa == CC:
        assert verificar_en_campo(como, solicitud_id).status_code == 409  # falta el informe final
        assert como("solicitante2").post(f"/api/solicitudes/{solicitud_id}/informe-final",
                                         files=[("informe", ("i.pdf", pdf_valido, "application/pdf"))]).status_code == 403
        assert entregar_informe(como, pdf_valido, solicitud_id)["extemporaneo"] is False
    else:
        assert como("solicitante").post(f"/api/solicitudes/{solicitud_id}/informe-final",
                                        files=[("informe", ("i.pdf", pdf_valido, "application/pdf"))]).status_code == 409
    assert como("solicitante").post(f"/api/cumplimiento/solicitudes/{solicitud_id}/verificacion",
                                    json={"porcentaje_cumplimiento": "100"}).status_code == 403
    r = verificar_en_campo(como, solicitud_id)
    assert r.status_code == 201 and r.json()["cumple"] is True, r.text
    assert _estado(como, solicitud_id) == "verificada"
    assert como("delegacion.toluca").get(f"/api/cumplimiento/solicitudes/{solicitud_id}/minuta").content[:4] == b"%PDF"

    # HU-23 / HU-24: última ministración → pagada.
    ultima = apoyo["ministraciones"][-1]
    assert ultima["condicion"] == "verificacion"
    solicitar_y_pagar(como, ultima["id"], "CH-FINAL")
    assert _estado(como, solicitud_id) == "pagada"
    assert como("finanzas").post(f"/api/apoyos/solicitudes/{solicitud_id}").status_code == 409  # cálculo fijo

    # HU-26: cierre de la convocatoria. El backlog v5 lo asigna a la Dirección de Restauración (R07);
    # la Dirección General conserva el permiso. Otros roles no pueden cerrar.
    assert como("finanzas").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar").status_code == 403
    r = como("direccion.restauracion").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar")
    assert r.status_code == 200, r.text
    resumen = r.json()["resumen"]
    assert resumen["beneficiarias"] == 1 and Decimal(resumen["monto_pagado"]) == Decimal(hectareas) * TARIFA
    assert _estado(como, solicitud_id) == "concluida"
    assert como("direccion.general").get(f"/api/cierre/convocatorias/{publicacion_id}/archivo").content[:4] == b"%PDF"
    # Cerrada: ninguna operación más.
    assert como("finanzas").post(f"/api/apoyos/solicitudes/{solicitud_id}").status_code == 409
    assert como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar").status_code == 409


# ---------- HU-17 ----------
def test_hu17_ca1_el_contrato_se_llena_con_superficie_actividades_y_monto(como, pdf_valido):
    """HU-17-CA-1. Con la solicitud aprobada, el contrato se llena con superficie, actividades y montos aprobados."""
    _, solicitud_id = hasta_aprobada(como, pdf_valido, CC, 5)
    r = como("direccion.general").post(f"/api/contratos/solicitudes/{solicitud_id}",
                                       json={"actividades": ["cajeteo"]})
    assert r.status_code == 201, r.text
    contrato = r.json()
    assert Decimal(contrato["superficie_ha"]) == Decimal("5") and "Cajeteo" in contrato["actividades"].splitlines()
    assert Decimal(contrato["monto_total"]) == Decimal("40000.00") and contrato["estado"] == "borrador"
    assert como("direccion.general").post(f"/api/contratos/solicitudes/{solicitud_id}",
                                          json={}).status_code == 409  # uno por solicitud
    assert como("direccion.general").post(f"/api/contratos/{contrato['id']}/enviar").status_code == 200
    assert como("direccion.general").get(f"/api/contratos/{contrato['id']}/archivo").content[:4] == b"%PDF"


def test_hu17_ca1_otras_actividades_escritas_a_mano_entran_al_contrato(como, pdf_valido):
    """HU-17-CA-1. Además de la lista, la Dirección puede escribir otras actividades, una por renglón."""
    _, solicitud_id = hasta_aprobada(como, pdf_valido, CC, 5)
    direccion = como("direccion.restauracion")
    contrato = direccion.post(f"/api/contratos/solicitudes/{solicitud_id}",
                              json={"actividades": [], "otras": "Colocar señalamientos.\n\n"}).json()
    assert contrato["actividades"].splitlines()[-1] == "Colocar señalamientos"
    assert contrato["actividades_otras"] == "Colocar señalamientos"



def test_hu17_ca1_solo_con_solicitud_aprobada(como, pdf_valido):
    """HU-17-CA-1. Una solicitud que no está aprobada no tiene contrato (409)."""
    _, solicitud_id = hasta_factible(como, pdf_valido)
    assert como("direccion.general").post(f"/api/contratos/solicitudes/{solicitud_id}",
                                          json={}).status_code == 409


def test_hu17_ca2_si_juridica_observa_regresa_a_ajuste_y_no_se_libera(como, pdf_valido):
    """HU-17-CA-2. Si Jurídica observa el contrato, regresa a ajuste y no se libera para firma."""
    _, solicitud_id = hasta_aprobada(como, pdf_valido, PS, 5)
    direccion, juridica = como("direccion.general"), como("unidad.juridica")
    contrato_id = direccion.post(f"/api/contratos/solicitudes/{solicitud_id}", json={}).json()["id"]
    assert direccion.post(f"/api/contratos/{contrato_id}/enviar").status_code == 200
    assert juridica.post(f"/api/contratos/{contrato_id}/observar", json={"observaciones": ""}).status_code == 422
    r = juridica.post(f"/api/contratos/{contrato_id}/observar", json={"observaciones": "Corregir el plazo."})
    assert r.json()["estado"] == "observado"
    assert juridica.post(f"/api/contratos/{contrato_id}/liberar").status_code == 409
    assert como("solicitante").get(f"/api/contratos/mio/{solicitud_id}").status_code == 404  # aún no liberado
    assert direccion.put(f"/api/contratos/{contrato_id}", json={"actividades": ["brechas"]}).status_code == 200
    assert direccion.post(f"/api/contratos/{contrato_id}/enviar").status_code == 200
    assert juridica.post(f"/api/contratos/{contrato_id}/liberar").json()["estado"] == "liberado"


def test_hu17_ca3_solo_la_direccion_elabora_y_solo_juridica_libera(como, pdf_valido):
    """HU-17-CA-3. Solo la Dirección elabora y solo `unidad_juridica` libera u observa."""
    _, solicitud_id = hasta_aprobada(como, pdf_valido, RHF, 5)
    for usuario in ("unidad.juridica", "finanzas", "delegacion.toluca", "solicitante"):
        assert como(usuario).post(f"/api/contratos/solicitudes/{solicitud_id}",
                                  json={}).status_code == 403
    contrato = como("direccion.general").post(f"/api/contratos/solicitudes/{solicitud_id}", json={}).json()
    contrato_id = contrato["id"]
    marcar_actividades(como("direccion.general"), contrato)
    como("direccion.general").post(f"/api/contratos/{contrato_id}/enviar")
    for usuario in ("direccion.general", "direccion.restauracion", "delegacion.toluca", "finanzas"):
        assert como(usuario).post(f"/api/contratos/{contrato_id}/liberar").status_code == 403
        assert como(usuario).post(f"/api/contratos/{contrato_id}/observar",
                                  json={"observaciones": "x"}).status_code == 403


# ---------- HU-18 ----------
def test_hu18_ca1_firma_en_plazo_deja_contratada_con_vigencia(como, pdf_valido):
    """HU-18-CA-1. Liberado y firmado dentro del plazo queda firmado y la solicitud pasa a `contratada`."""
    _, solicitud_id, contrato_id = hasta_contratada(como, pdf_valido, PS, 5)
    contrato = como("delegacion.toluca").get(f"/api/contratos/{contrato_id}").json()
    assert contrato["estado"] == "firmado" and contrato["fecha_fin"] is not None
    assert _estado(como, solicitud_id) == "contratada"
    assert como("delegacion.toluca").get(f"/api/contratos/{contrato_id}/archivo-firmado").content[:4] == b"%PDF"


def test_hu18_ca2_sin_firma_en_plazo_se_marca_la_baja(como, pdf_valido):
    """HU-18-CA-2. Si se agota el plazo sin firma, el sistema marca la baja."""
    from app.servicios.contratos import servicio
    _, solicitud_id = hasta_aprobada(como, pdf_valido, CC, 5)
    contrato_id = contrato_hasta_liberado(como, solicitud_id)
    contrato = como("direccion.general").get(f"/api/contratos/{contrato_id}").json()
    limite = date.fromisoformat(contrato["fecha_limite_firma"])
    sesion = _sesion()
    assert servicio.vencer(sesion, hoy=limite) == []  # el último día todavía cuenta
    afectadas = servicio.vencer(sesion, hoy=limite + timedelta(days=1))
    ids = [s.id for s in afectadas]
    sesion.commit()
    sesion.close()
    assert ids == [solicitud_id]
    assert _estado(como, solicitud_id) == "baja"
    assert como("direccion.general").get(f"/api/contratos/{contrato_id}").json()["estado"] == "vencido"
    assert como("solicitante").post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf_valido)).status_code == 409


def test_hu18_ca3_el_plazo_cuenta_10_dias_habiles_con_inhabiles(como, pdf_valido):
    """HU-18-CA-3. El plazo cuenta 10 días hábiles con el calendario de inhábiles."""
    from app.servicios.contratos import servicio
    from app.servicios.seguimiento.plazos import inhabiles, sumar_dias_habiles
    _, solicitud_id = hasta_aprobada(como, pdf_valido, CC, 5)
    contrato_id = contrato_hasta_liberado(como, solicitud_id)
    sesion = _sesion()
    contrato = servicio.obtener(sesion, contrato_id)
    assert contrato.fecha_limite_firma == sumar_dias_habiles(fecha_hoy(), 10, inhabiles(sesion))
    assert (contrato.fecha_limite_firma - fecha_hoy()).days >= 10
    sesion.close()


def test_hu18_ca4_solo_la_duena_sube_y_solo_la_delegacion_valida_un_rechazo_exige_motivo(como, pdf_valido):
    """HU-18-CA-4. Solo la dueña sube el archivo y solo la Delegación lo valida; un rechazo exige motivo."""
    _, solicitud_id = hasta_aprobada(como, pdf_valido, RHF, 5)
    contrato_id = contrato_hasta_liberado(como, solicitud_id)
    assert como("solicitante").post(f"/api/contratos/{contrato_id}/firmado",
                                    files={"archivo": ("x.pdf", b"no es pdf", "application/pdf")}).status_code == 422
    assert como("solicitante").post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf_valido)).status_code == 200
    delegacion = como("delegacion.toluca")
    assert delegacion.post(f"/api/contratos/{contrato_id}/validar-firma", json={"aceptar": False}).status_code == 422
    r = delegacion.post(f"/api/contratos/{contrato_id}/validar-firma",
                        json={"aceptar": False, "motivo": "La firma no coincide."})
    assert r.json()["estado"] == "liberado" and r.json()["motivo_rechazo_firma"] == "La firma no coincide."
    assert como("solicitante").post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf_valido)).status_code == 200
    assert delegacion.post(f"/api/contratos/{contrato_id}/validar-firma", json={"aceptar": True}).status_code == 200


# ---------- HU-22 ----------
def test_hu22_ca2_ca3_tope_y_calendarios_con_decimal():
    """HU-22-CA-2 y CA-3. El tope limita la superficie y los calendarios reparten con Decimal."""
    from app.servicios.apoyos import calculo, ministraciones
    monto, considerada, tope = calculo.calcular_monto(Decimal("250"), CC, TARIFA)
    assert (monto, considerada, tope) == (Decimal("1600000.00"), Decimal("200"), True)
    monto, considerada, tope = calculo.calcular_monto(Decimal("180"), PS, TARIFA)
    assert (considerada, tope) == (Decimal("150"), True)
    assert ministraciones.calendario(CC, Decimal("5")) == ministraciones.CALENDARIO_UNICO
    assert ministraciones.calendario(CC, Decimal("5.01")) == ministraciones.CALENDARIO_70_30
    assert ministraciones.calendario(PS, Decimal("1")) == ministraciones.CALENDARIO_70_30
    partes = ministraciones.repartir(Decimal("100.01"), ministraciones.CALENDARIO_70_30)
    assert [p[1] for p in partes] == [Decimal("70.01"), Decimal("30.00")]
    assert sum(p[1] for p in partes) == Decimal("100.01")


def test_hu22_ca1_ca4_solo_con_contrato_firmado_solo_finanzas_y_recalculable_hasta_el_pago(como, pdf_valido):
    """HU-22-CA-1 y CA-4. Con el contrato firmado se muestra monto y calendario; solo `finanzas` calcula."""
    _, solicitud_id = hasta_aprobada(como, pdf_valido, PS, 10)
    assert como("finanzas").post(f"/api/apoyos/solicitudes/{solicitud_id}").status_code == 409
    contrato_id = contrato_hasta_liberado(como, solicitud_id)
    como("solicitante").post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf_valido))
    como("delegacion.toluca").post(f"/api/contratos/{contrato_id}/validar-firma", json={"aceptar": True})
    pendientes = como("finanzas").get("/api/apoyos/pendientes").json()["solicitudes"]
    assert [s["solicitud_id"] for s in pendientes] == [solicitud_id]
    apoyo = calcular_apoyo(como, solicitud_id)
    assert apoyo["fijo"] is False and Decimal(apoyo["monto_total"]) == Decimal("80000.00")
    assert [m["monto"] for m in apoyo["ministraciones"]] == ["56000.00", "24000.00"]
    assert calcular_apoyo(como, solicitud_id)["monto_total"] == "80000.00"  # recalculable
    assert como("direccion.general").get(f"/api/apoyos/solicitudes/{solicitud_id}").status_code == 200
    primera = apoyo["ministraciones"][0]["id"]
    assert como("direccion.restauracion").post(f"/api/pagos/ministraciones/{primera}/solicitar").status_code == 201
    assert como("finanzas").post(f"/api/apoyos/solicitudes/{solicitud_id}").status_code == 409  # ya fijo
    assert como("finanzas").get(f"/api/apoyos/solicitudes/{solicitud_id}").json()["fijo"] is True


# ---------- HU-23 y HU-24 ----------
def test_hu23_ca1_la_solicitud_de_pago_arma_su_soporte_y_la_ultima_exige_verificacion(como, pdf_valido):
    """HU-23-CA-1. La solicitud de pago arma el soporte del expediente; la última exige verificación favorable."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, RHF, 5)
    apoyo = calcular_apoyo(como, solicitud_id)
    r = como("direccion.restauracion").post(f"/api/pagos/ministraciones/{apoyo['ministraciones'][0]['id']}/solicitar")
    assert r.status_code == 201, r.text
    assert r.json()["estado"] == "solicitada" and "Contrato firmado" in r.json()["soporte"]
    assert como("finanzas").get(f"/api/pagos/solicitudes/{r.json()['id']}/oficio").content[:4] == b"%PDF"
    assert como("direccion.restauracion").post(
        f"/api/pagos/ministraciones/{apoyo['ministraciones'][0]['id']}/solicitar").status_code == 409  # una sola
    assert como("direccion.restauracion").post(
        f"/api/pagos/ministraciones/{apoyo['ministraciones'][1]['id']}/solicitar").status_code == 409


def test_hu23_ca2_sin_contrato_firmado_responde_409(como, pdf_valido):
    """HU-23-CA-2. Sin contrato firmado, la solicitud de pago responde 409."""
    from app.nucleo.excepciones import Conflicto
    from app.servicios.autenticacion.modelos import Usuario
    from app.servicios.contratos.modelos import Contrato
    from app.servicios.pagos import servicio as pagos
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    apoyo = calcular_apoyo(como, solicitud_id)
    sesion = _sesion()
    sesion.query(Contrato).filter_by(solicitud_id=solicitud_id).one().estado = "firma_cargada"  # sin validar
    usuario = sesion.query(Usuario).filter_by(correo="direccion.restauracion@probosque.test").one()
    with pytest.raises(Conflicto, match="contrato firmado"):
        pagos.solicitar(sesion, apoyo["ministraciones"][0]["id"], usuario)
    sesion.rollback()
    sesion.close()


def test_hu24_ca1_el_pago_se_registra_con_cheque_y_monto_exacto(como, pdf_valido):
    """HU-24-CA-1. Finanzas registra fecha, monto, medio y referencia (cheque o depósito)."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    apoyo = calcular_apoyo(como, solicitud_id)
    sp = como("direccion.restauracion").post(
        f"/api/pagos/ministraciones/{apoyo['ministraciones'][0]['id']}/solicitar").json()
    finanzas = como("finanzas")
    base = {"fecha": fecha_hoy().isoformat(), "monto": sp["monto"], "medio": "cheque", "referencia": "CH-9"}
    ruta = f"/api/pagos/solicitudes/{sp['id']}/pagar"
    assert finanzas.post(ruta, json={**base, "medio": "efectivo"}).status_code == 422
    assert finanzas.post(ruta, json={**base, "medio": "deposito"}).status_code == 409  # sin CLABE (HU-19)
    assert finanzas.post(ruta, json={**base, "monto": "1.00"}).status_code == 422
    assert finanzas.post(ruta, json={**base, "referencia": ""}).status_code == 422
    assert finanzas.post(ruta, json={**base, "fecha": (fecha_hoy() + timedelta(days=1)).isoformat()}).status_code == 422
    r = finanzas.post(ruta, json=base)
    assert r.status_code == 200 and r.json()["pago"]["con_retraso"] is False
    assert finanzas.post(ruta, json=base).status_code == 409


def test_hu24_ca2_sin_atender_en_5_dias_habiles_queda_vencida_y_aun_se_paga(como, pdf_valido):
    """HU-24-CA-2. Una solicitud de pago sin atender en 5 días hábiles se marca vencida; aún se puede pagar."""
    from app.servicios.pagos import servicio as pagos
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, RHF, 5)
    apoyo = calcular_apoyo(como, solicitud_id)
    sp = como("direccion.restauracion").post(
        f"/api/pagos/ministraciones/{apoyo['ministraciones'][0]['id']}/solicitar").json()
    limite = date.fromisoformat(sp["fecha_limite_pago"])
    sesion = _sesion()
    assert pagos.vencer(sesion, hoy=limite) == []
    assert len(pagos.vencer(sesion, hoy=limite + timedelta(days=1))) == 1
    sesion.commit()
    sesion.close()
    assert como("finanzas").get(f"/api/pagos/solicitudes/{sp['id']}").json()["estado"] == "vencida"
    r = como("finanzas").post(f"/api/pagos/solicitudes/{sp['id']}/pagar", json={
        "fecha": fecha_hoy().isoformat(), "monto": sp["monto"], "medio": "cheque", "referencia": "CH-TARDE"})
    assert r.status_code == 200 and r.json()["pago"]["con_retraso"] is True


# ---------- HU-20 ----------
def test_hu20_ca1_ca3_informe_con_evidencias_solo_en_cc(como, pdf_valido):
    """HU-20-CA-1 y CA-3. El informe con evidencias queda recibido; solo aplica a CC."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, CC, 5)
    sin_evidencias = como("solicitante").post(f"/api/solicitudes/{solicitud_id}/informe-final",
                                              files=[("informe", ("i.pdf", pdf_valido, "application/pdf"))])
    assert sin_evidencias.status_code == 422
    r = como("solicitante").post(f"/api/solicitudes/{solicitud_id}/informe-final",
                                 files=[("informe", ("i.pdf", pdf_valido, "application/pdf")),
                                        ("evidencias", ("e.png", FOTO, "image/png"))])
    assert r.status_code == 201 and r.json()["extemporaneo"] is False and r.json()["evidencias"] == 1
    assert como("solicitante").post(f"/api/solicitudes/{solicitud_id}/informe-final",
                                    files=[("informe", ("i.pdf", pdf_valido, "application/pdf"))]).status_code == 409


def test_hu20_ca1_maximo_tres_fotos_y_visor_propio(como, pdf_valido):
    """HU-20-CA-1 (corrección del equipo). De 1 a 3 fotos JPG o PNG; la persona beneficiaria ve su informe entregado."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, CC, 5)
    ruta = f"/api/solicitudes/{solicitud_id}/informe-final"
    informe = ("informe", ("i.pdf", pdf_valido, "application/pdf"))
    cuatro = [("evidencias", (f"e{i}.png", FOTO, "image/png")) for i in range(4)]
    assert como("solicitante").post(ruta, files=[informe, *cuatro]).status_code == 422
    assert como("solicitante").post(ruta, files=[informe, ("evidencias", ("e.pdf", pdf_valido, "application/pdf"))]).status_code == 422
    r = como("solicitante").post(ruta, files=[informe, *cuatro[:3]])
    assert r.status_code == 201 and r.json()["evidencias"] == 3 and len(r.json()["fotos"]) == 3
    assert como("solicitante").get(f"{ruta}/archivos/{r.json()['archivo_id']}").status_code == 200
    assert como("solicitante2").get(f"{ruta}/archivos/{r.json()['archivo_id']}").status_code == 403


def test_hu20_ca2_fuera_de_plazo_queda_extemporaneo(como, pdf_valido):
    """HU-20-CA-2. Si se entrega después del último día del contrato, queda marcado como extemporáneo."""
    from app.servicios.autenticacion.modelos import Usuario
    from app.servicios.contratos.modelos import Contrato
    from app.servicios.cumplimiento import servicio
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, CC, 5)
    sesion = _sesion()
    contrato = sesion.query(Contrato).filter_by(solicitud_id=solicitud_id).one()
    usuario = sesion.query(Usuario).filter_by(correo="solicitante@probosque.test").one()
    informe = servicio.entregar_informe(sesion, solicitud_id, usuario, ("i.pdf", pdf_valido), [("e.png", FOTO)],
                                        hoy=contrato.fecha_fin + timedelta(days=1))
    assert informe.extemporaneo is True
    sesion.rollback()
    sesion.close()


def test_hu20_la_delegacion_ve_el_pdf_y_las_evidencias_del_informe(como, pdf_valido):
    """HU-20-CA-1. Al verificar, la Delegación consulta el informe en PDF y sus evidencias; nada más del sistema."""
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, CC, 5)
    base = f"/api/cumplimiento/solicitudes/{solicitud_id}/informe"
    assert como("delegacion.toluca").get(base).json()["informe"] is None
    como("solicitante").post(f"/api/solicitudes/{solicitud_id}/informe-final",
                             files=[("informe", ("i.pdf", pdf_valido, "application/pdf")),
                                    ("evidencias", ("e.png", FOTO, "image/png"))])
    informe = como("delegacion.toluca").get(base).json()["informe"]
    assert len(informe["evidencias"]) == 1
    assert como("delegacion.toluca").get(f"{base}/archivos/{informe['archivo_id']}").content[:4] == b"%PDF"
    evidencia = informe["evidencias"][0]["id"]
    assert como("delegacion.toluca").get(f"{base}/archivos/{evidencia}").status_code == 200
    assert como("delegacion.toluca").get(f"{base}/archivos/{informe['archivo_id'] + 9999}").status_code == 404
    assert como("solicitante").get(base).status_code == 403


# ---------- HU-21 ----------
def test_hu21_ca1_cumple_emite_minuta_y_habilita_el_pago(como, pdf_valido):
    """HU-21-CA-1. Si la persona beneficiaria cumple, se emite la minuta y se solicita el pago."""
    _, solicitud_id, _ = hasta_verificada(como, pdf_valido, PS, 5)
    assert _estado(como, solicitud_id) == "verificada"
    por_solicitar = como("finanzas").get("/api/pagos").json()["por_solicitar"]
    assert any(m["solicitud_id"] == solicitud_id and m["lista"] for m in por_solicitar)


def test_hu21_ca2_por_debajo_del_minimo_abre_posible_incumplimiento_y_bloquea_el_cierre(como, pdf_valido):
    """HU-21-CA-2. Menos del mínimo: no se solicita pago, hay posible incumplimiento y HU-26 se bloquea."""
    publicacion_id, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    calcular_apoyo(como, solicitud_id)
    r = verificar_en_campo(como, solicitud_id, porcentaje="99.99")  # PS exige 100 %
    assert r.status_code == 201 and r.json()["cumple"] is False and r.json()["minimo_requerido"] == "100.00"
    assert _estado(como, solicitud_id) == "posible_incumplimiento"
    assert como("delegacion.toluca").get(f"/api/cumplimiento/solicitudes/{solicitud_id}/minuta").content[:4] == b"%PDF"
    assert verificar_en_campo(como, solicitud_id).status_code == 409  # ya no está contratada
    cierre = como("direccion.general")
    assert cierre.get(f"/api/cierre/convocatorias/{publicacion_id}").json()["bloqueos"]
    assert cierre.post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar").status_code == 409
    assert _estado(como, solicitud_id) == "posible_incumplimiento"


def test_hu21_ca3_los_minimos_son_por_programa():
    """HU-21-CA-3. RHF 70 %, PS 100 % y CC 70 %."""
    from app.servicios.cumplimiento.servicio import MINIMOS
    assert MINIMOS == {RHF: Decimal("70"), PS: Decimal("100"), CC: Decimal("70")}


# ---------- HU-26 ----------
def test_hu26_ca2_el_cierre_se_bloquea_con_pagos_pendientes(como, pdf_valido):
    """HU-26-CA-2. El cierre se bloquea con solicitudes de pago sin pagar."""
    publicacion_id, solicitud_id, ministraciones = hasta_verificada(como, pdf_valido, PS, 5)
    ultima = next(m for m in ministraciones if m["condicion"] == "verificacion")
    como("direccion.restauracion").post(f"/api/pagos/ministraciones/{ultima['id']}/solicitar")
    r = como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar")
    assert r.status_code == 409 and "sin pagar" in r.json()["mensaje"]
    assert _estado(como, solicitud_id) == "verificada"


def test_hu26_ca1_cierre_consolida_y_pasa_las_pagadas_a_concluida(como, pdf_valido):
    """HU-26-CA-1. El cierre consolida el ejercicio y las solicitudes pagadas pasan a `concluida`."""
    publicacion_id, solicitud_id = hasta_pagada(como, pdf_valido, RHF, 5)
    antes = como("direccion.general").get(f"/api/cierre/convocatorias/{publicacion_id}").json()
    assert antes["cerrada"] is False and antes["bloqueos"] == []
    r = como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar")
    assert r.status_code == 200 and r.json()["cerrada"] is True
    assert r.json()["resumen"]["beneficiarias"] == 1
    assert _estado(como, solicitud_id) == "concluida"
    assert como("direccion.general").get("/api/cierre/convocatorias").json()["convocatorias"][0]["cerrada"] is True


# ---------- migraciones ----------
def test_migraciones_0009_y_0010_desde_base_vacia_coinciden_con_los_modelos():
    """`alembic upgrade head` desde una base vacía: lo que agregan la 0009 y la 0010 coincide con los modelos."""
    import os
    import subprocess
    import sys

    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url
    base = make_url(os.environ["URL_BASE_DATOS"])
    nombre = "probosque_migracion_ciclo"
    admin = create_engine(base.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as con:
        con.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
        con.execute(text(f'CREATE DATABASE "{nombre}"'))
    entorno = {**os.environ, "URL_BASE_DATOS": base.set(database=nombre).render_as_string(hide_password=False)}
    try:
        r = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], env=entorno,
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stdout + r.stderr
        from alembic.autogenerate import compare_metadata
        from alembic.migration import MigrationContext
        from app.modelos import Base
        motor = create_engine(entorno["URL_BASE_DATOS"])
        with motor.connect() as con:
            diferencias = compare_metadata(MigrationContext.configure(con), Base.metadata)
        motor.dispose()
        propias = {"contratos", "calculos_apoyo", "ministraciones", "informes_finales",
                   "verificaciones_cumplimiento", "solicitudes_pago", "pagos", "cierres_convocatoria"}
        for diferencia in diferencias:
            for operacion in (diferencia if isinstance(diferencia, list) else [diferencia]):
                texto = repr(operacion)
                assert not any(f"'{t}'" in texto or f"<{t}>" in texto for t in propias), texto
    finally:
        with admin.connect() as con:
            con.execute(text(f'DROP DATABASE IF EXISTS "{nombre}" WITH (FORCE)'))
        admin.dispose()
