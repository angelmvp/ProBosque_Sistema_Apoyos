"""HU-14: priorización, lista de espera por cupo y por presupuesto, y envío al comité."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import text

from app.nucleo import base_datos
from app.servicios.priorizacion.asignacion import Candidata, asignar
from pruebas.ayudas import hasta_dictaminada, hasta_factible, hasta_recibida, publicar_si_falta

D = Decimal
BASE = datetime(2026, 12, 1, tzinfo=timezone.utc)
TODO = {"zona_prioritaria": True, "sin_sobreposicion": True, "primera_vez": True}


def _c(id_, puntaje, monto, dias=0, folio=None):
    return Candidata(id_, puntaje, BASE + timedelta(days=dias), folio or f"CC2026-{id_:02d}", D(monto))


def _resumen(filas):
    return [(f.solicitud_id, f.resultado, f.motivo, f.orden_lista_espera, f.presupuesto_restante) for f in filas]


# ---------- algoritmo de 6.3 (puro) ----------

def test_ejemplo_obligatorio_un_millon_y_tres_cupos():
    """HU-14-CA-1, CA-2, CA-4, CA-5: el ejemplo del plan, con 'se sigue con la siguiente'."""
    filas = asignar([_c(1, 90, 400_000), _c(2, 85, 700_000), _c(3, 80, 300_000), _c(4, 70, 200_000),
                     _c(5, 60, 50_000)], 3, D(1_000_000))
    assert _resumen(filas) == [
        (1, "asignada", "", None, D(600_000)),
        (2, "lista_espera", "presupuesto_insuficiente", 1, D(600_000)),
        (3, "asignada", "", None, D(300_000)),
        (4, "asignada", "", None, D(100_000)),
        (5, "lista_espera", "cupo_agotado", 2, D(100_000)),
    ]
    assert [f.posicion for f in filas] == [1, 2, 3, 4, 5]


def test_empate_de_puntaje_gana_la_fecha_de_registro_mas_antigua():
    """HU-14-CA-3, y por último por folio."""
    filas = asignar([_c(1, 80, 100, dias=5), _c(2, 80, 100, dias=1), _c(3, 80, 100, dias=1, folio="CC2026-00")],
                    1, D(1000))
    assert [f.solicitud_id for f in filas] == [3, 2, 1]
    assert [f.resultado for f in filas] == ["asignada", "lista_espera", "lista_espera"]


def test_cupos_cero_todo_a_lista_de_espera_por_cupo():
    filas = asignar([_c(1, 90, 100), _c(2, 80, 100)], 0, D(1000))
    assert {f.motivo for f in filas} == {"cupo_agotado"} and [f.orden_lista_espera for f in filas] == [1, 2]


def test_presupuesto_cero_a_lista_de_espera_salvo_monto_cero():
    filas = asignar([_c(1, 90, 100), _c(2, 80, 0)], 3, D(0))
    assert _resumen(filas) == [(1, "lista_espera", "presupuesto_insuficiente", 1, D(0)),
                               (2, "asignada", "", None, D(0))]


def test_monto_cero_consume_un_cupo_sin_gastar_presupuesto():
    filas = asignar([_c(1, 90, 0), _c(2, 80, 500)], 1, D(500))
    assert _resumen(filas) == [(1, "asignada", "", None, D(500)), (2, "lista_espera", "cupo_agotado", 1, D(500))]


def test_una_sola_solicitud_que_excede_todo_el_presupuesto():
    filas = asignar([_c(1, 90, 2_000_000)], 3, D(1_000_000))
    assert _resumen(filas) == [(1, "lista_espera", "presupuesto_insuficiente", 1, D(1_000_000))]


def test_sin_candidatas_no_hay_filas():
    assert asignar([], 3, D(1000)) == []


def test_la_suma_asignada_nunca_supera_presupuesto_ni_cupos():
    """HU-14-CA-5 como propiedad."""
    candidatas = [_c(i, 100 - i, 30_000 + 7_000 * (i % 5)) for i in range(1, 25)]
    for cupos, presupuesto in ((3, D(100_000)), (10, D(250_000)), (24, D(1_000_000)), (5, D(1))):
        filas = asignar(candidatas, cupos, presupuesto)
        asignadas = [f for f in filas if f.resultado == "asignada"]
        assert len(asignadas) <= cupos and sum(f.monto for f in asignadas) <= presupuesto
        assert min(f.presupuesto_restante for f in filas) >= 0


# ---------- flujo con varios roles ----------

def _escenario(como, pdf, priorizacion):
    """Cuatro solicitudes factibles de CC con puntajes 75, 70, 55 y 30 y montos de 40k, 16k, 80k y 40k."""
    datos = [("solicitante", 5, TODO), ("solicitante2", 2, TODO),
             ("solicitante3", 10, {"zona_prioritaria": True}), ("solicitante4", 5, {})]
    ids = []
    for usuario, hectareas, viabilidad in datos:
        _, solicitud_id = hasta_factible(como, pdf, usuario=usuario, hectareas=hectareas,
                                         viabilidad=viabilidad, priorizacion=priorizacion)
        ids.append(solicitud_id)
    return ids


def test_hu14_flujo_ca1_a_ca7(como, pdf_valido):
    """HU-14-CA-1 a CA-7 de punta a punta: factibles → propuesta → lista de espera → regenerar → enviar."""
    ids = _escenario(como, pdf_valido, {"presupuesto_total": "100000", "cupos_maximos": 3, "tarifa_por_ha": "8000"})
    a, b, c, d = ids
    restauracion = como("direccion.restauracion")
    convocatoria = restauracion.get("/api/priorizacion/convocatorias").json()["convocatorias"][0]
    assert convocatoria["factibles"] == 4 and convocatoria["con_puntaje"] == 4 and convocatoria["datos_completos"]
    publicacion_id = convocatoria["id"]
    # CA-7: solo la Dirección genera y envía
    for usuario in ("solicitante", "unidad.juridica", "coordinador.tecnico", "delegacion.toluca", "finanzas"):
        cliente = como(usuario)
        assert cliente.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").status_code == 403
        assert cliente.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta/enviar").status_code == 403
    propuesta = restauracion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").json()
    filas = propuesta["items"]
    # CA-1 y CA-3: por puntaje descendente; CA-2: sin presupuesto pasa a espera y se sigue con la siguiente
    assert [(f["solicitud_id"], f["puntaje"]) for f in filas] == [(a, 75), (b, 70), (c, 55), (d, 30)]
    assert [(f["resultado_propuesto"], f["motivo"], f["orden_lista_espera"]) for f in filas] == [
        ("asignada", "", None), ("asignada", "", None), ("lista_espera", "presupuesto_insuficiente", 1),
        ("asignada", "", None)]
    # CA-5: cada fila trae el presupuesto restante y no se rebasa
    assert [f["presupuesto_restante"] for f in filas] == ["60000.00", "44000.00", "44000.00", "4000.00"]
    assert propuesta["total_asignado"] == "96000.00" and propuesta["cupos_usados"] == 3
    assert propuesta["valores_de_referencia"] is True and propuesta["estado"] == "propuesta"
    # CA-4: con un cupo menos, el corte es por cupo
    sesion = base_datos.nueva_sesion()
    sesion.execute(text("UPDATE publicaciones SET cupos_maximos = 2 WHERE id = :i"), {"i": publicacion_id})
    sesion.commit()
    sesion.close()
    # CA-6: se regenera mientras no se envíe (reemplaza la propuesta)
    filas = restauracion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").json()["items"]
    assert [(f["resultado_propuesto"], f["motivo"], f["orden_lista_espera"]) for f in filas] == [
        ("asignada", "", None), ("asignada", "", None), ("lista_espera", "cupo_agotado", 1),
        ("lista_espera", "cupo_agotado", 2)]
    assert len(restauracion.get(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").json()["items"]) == 4
    # enviar al comité; después ya no se regenera ni se vuelve a enviar (409)
    enviada = como("direccion.general").post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta/enviar")
    assert enviada.status_code == 200 and enviada.json()["estado"] == "enviada_comite"
    assert enviada.json()["enviada_en"]
    assert restauracion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").status_code == 409
    assert restauracion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta/enviar").status_code == 409
    # D15: las solicitudes no cambian de estado con la propuesta
    assert como("solicitante").get(f"/api/solicitudes/{a}").json()["estado"] == "factible"


def test_hu14_sin_presupuesto_cupos_y_tarifa_no_se_puede_priorizar(como, pdf_valido):
    _, solicitud_id = hasta_factible(como, pdf_valido)  # convocatoria sin datos de priorización
    direccion = como("direccion.general")
    publicacion_id = direccion.get("/api/priorizacion/convocatorias").json()["convocatorias"][0]["id"]
    r = direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta")
    assert r.status_code == 409 and "presupuesto" in r.json()["mensaje"]


def test_hu14_sin_solicitudes_factibles_responde_409_con_mensaje(como, pdf_valido):
    publicar_si_falta(como, "capturando_carbono", priorizacion={
        "presupuesto_total": "1000", "cupos_maximos": 1, "tarifa_por_ha": "10"})
    direccion = como("direccion.general")
    publicacion_id = direccion.get("/api/publicaciones").json()[0]["id"]
    r = direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta")
    assert r.status_code == 409 and "factibles" in r.json()["mensaje"]
    assert direccion.get(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").status_code == 404


def test_hu14_solo_entran_las_factibles(como, pdf_valido):
    """Las solicitudes recibidas o dictaminadas (sin dictamen jurídico) no entran en la propuesta."""
    prior = {"presupuesto_total": "500000", "cupos_maximos": 5, "tarifa_por_ha": "8000"}
    _, factible = hasta_factible(como, pdf_valido, priorizacion=prior)
    hasta_dictaminada(como, pdf_valido, usuario="solicitante2")
    hasta_recibida(como, pdf_valido, usuario="solicitante3")
    direccion = como("direccion.general")
    publicacion_id = direccion.get("/api/priorizacion/convocatorias").json()["convocatorias"][0]["id"]
    filas = direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").json()["items"]
    assert [f["solicitud_id"] for f in filas] == [factible]


def test_hu14_el_monto_se_calcula_si_la_solicitud_no_lo_traia(como, pdf_valido):
    """Si `monto_solicitado` es nulo al priorizar, se calcula en ese momento."""
    _, solicitud_id = hasta_factible(como, pdf_valido, priorizacion={
        "presupuesto_total": "100000", "cupos_maximos": 2, "tarifa_por_ha": "8000"})
    sesion = base_datos.nueva_sesion()
    sesion.execute(text("UPDATE solicitudes SET monto_solicitado = NULL WHERE id = :i"), {"i": solicitud_id})
    sesion.commit()
    sesion.close()
    direccion = como("direccion.general")
    publicacion_id = direccion.get("/api/priorizacion/convocatorias").json()["convocatorias"][0]["id"]
    fila = direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").json()["items"][0]
    assert fila["monto"] == "40000.00"
