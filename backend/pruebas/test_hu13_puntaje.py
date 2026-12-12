"""HU-13: puntaje de las solicitudes factibles (valores de referencia, 100 pts)."""
from decimal import Decimal

import pytest

from app.servicios.priorizacion import puntaje as reglas
from pruebas.ayudas import hasta_dictaminada, hasta_factible

TODO = {"zona_prioritaria": True, "sin_sobreposicion": True, "primera_vez": True}
PRIORIZACION = {"presupuesto_total": "1000000", "cupos_maximos": 3, "tarifa_por_ha": "8000"}


def _puntos(detalle):
    return {f["clave"]: f["puntos"] for f in detalle}


@pytest.mark.parametrize("hectareas,puntos", [
    ("0.5", 5), ("0.999", 5), ("1", 10), ("4.999", 10), ("5", 15), ("19.999", 15), ("20", 20), ("500", 20),
    ("0", 0), (None, 0)])
def test_hu13_ca3_cada_tramo_de_superficie_da_lo_correcto(hectareas, puntos):
    """HU-13-CA-3: tramos de superficie."""
    assert reglas.puntos_superficie(None if hectareas is None else Decimal(hectareas)) == puntos


def test_hu13_ca3_la_tabla_suma_100():
    assert reglas.MAXIMO == 100 and sum(m for _, _, m in reglas.CRITERIOS) == 100


def test_hu13_ca1_ca3_calcula_al_quedar_factible_y_muestra_el_desglose(como, pdf_valido):
    """HU-13-CA-1: con dictamen técnico favorable suma los criterios y muestra el desglose; CA-3: máximo 100."""
    _, solicitud_id = hasta_factible(
        como, pdf_valido, hectareas=25, viabilidad=TODO, priorizacion=PRIORIZACION,
        grupos=["Pueblos y comunidades indígenas", "Personas repatriadas"])
    r = como("direccion.general").get(f"/api/priorizacion/solicitudes/{solicitud_id}/puntaje")
    assert r.status_code == 200, r.text
    puntaje = r.json()
    assert puntaje["total"] == 100 and puntaje["maximo"] == 100
    assert _puntos(puntaje["detalle"]) == {
        "superficie": 20, "zona_prioritaria": 25, "sin_sobreposicion": 15, "sin_sancion_profepa": 15,
        "comunidad_indigena": 10, "grupo_vulnerable": 10, "primera_vez": 5}
    assert all({"criterio", "puntos", "maximo", "origen", "dato"} <= set(f) for f in puntaje["detalle"])


def test_hu13_ca2_un_criterio_sin_evidencia_no_suma_puntos(como, pdf_valido):
    """HU-13-CA-2: sin casillas del dictamen técnico, sin grupos y con sanción PROFEPA, solo suma la superficie."""
    _, solicitud_id = hasta_factible(como, pdf_valido, hectareas=5, dictamen_juridico={"sancion_profepa": True})
    puntaje = como("direccion.general").get(f"/api/priorizacion/solicitudes/{solicitud_id}/puntaje").json()
    assert _puntos(puntaje["detalle"]) == {
        "superficie": 15, "zona_prioritaria": 0, "sin_sobreposicion": 0, "sin_sancion_profepa": 0,
        "comunidad_indigena": 0, "grupo_vulnerable": 0, "primera_vez": 0}
    assert puntaje["total"] == 15


def test_hu13_mujeres_cuenta_como_grupo_vulnerable_y_no_como_indigena(como, pdf_valido):
    _, solicitud_id = hasta_factible(como, pdf_valido, grupos=["Mujeres"])
    puntos = _puntos(como("direccion.general").get(
        f"/api/priorizacion/solicitudes/{solicitud_id}/puntaje").json()["detalle"])
    assert puntos["grupo_vulnerable"] == 10 and puntos["comunidad_indigena"] == 0


def test_hu13_ca4_no_calcula_si_la_solicitud_no_esta_factible(como, pdf_valido):
    """HU-13-CA-4: 409 si no está factible."""
    _, solicitud_id = hasta_dictaminada(como, pdf_valido)
    r = como("direccion.general").post(f"/api/priorizacion/solicitudes/{solicitud_id}/puntaje")
    assert r.status_code == 409
    assert como("direccion.general").get(f"/api/priorizacion/solicitudes/{solicitud_id}/puntaje").status_code == 404


def test_hu13_ca5_mismos_datos_mismo_resultado_y_se_congela_al_enviar(como, pdf_valido):
    """HU-13-CA-5: determinista; al enviar la propuesta el puntaje se congela y ya no se recalcula."""
    _, solicitud_id = hasta_factible(como, pdf_valido, viabilidad=TODO, priorizacion=PRIORIZACION)
    direccion = como("direccion.restauracion")
    url = f"/api/priorizacion/solicitudes/{solicitud_id}/puntaje"
    primero = direccion.post(url).json()
    segundo = direccion.post(url).json()
    assert primero["total"] == segundo["total"] and primero["detalle"] == segundo["detalle"]
    publicacion_id = direccion.get("/api/priorizacion/convocatorias").json()["convocatorias"][0]["id"]
    assert direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").status_code == 200
    assert direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta/enviar").status_code == 200
    r = direccion.post(url)
    assert r.status_code == 409
    assert direccion.get(url).json()["congelado"] is True


def test_hu13_ca6_la_respuesta_indica_valores_de_referencia(como, pdf_valido):
    """HU-13-CA-6."""
    _, solicitud_id = hasta_factible(como, pdf_valido)
    puntaje = como("direccion.general").get(f"/api/priorizacion/solicitudes/{solicitud_id}/puntaje").json()
    assert puntaje["valores_de_referencia"] is True and "referencia" in puntaje["nota"].lower()


def test_hu13_permisos(como, pdf_valido):
    _, solicitud_id = hasta_factible(como, pdf_valido)
    url = f"/api/priorizacion/solicitudes/{solicitud_id}/puntaje"
    assert como("solicitante").get(url).status_code == 403
    assert como("tecnico.dictaminador").get(url).status_code == 403
    assert como("unidad.juridica").get(url).status_code == 200  # consulta
    assert como("unidad.juridica").post(url).status_code == 403  # pero no calcula
