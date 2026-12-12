"""Ajustes del Sprint 4 al comparar las pantallas con los mockups (HU-12, HU-15)."""
from pruebas.ayudas import hasta_dictaminada, hasta_propuesta_enviada, hasta_factible


def test_hu12_la_pantalla_juridica_muestra_el_dictamen_tecnico_previo(como, pdf_valido):
    """Mockup HU-12: «Dictamen técnico previo: Procede»."""
    _, solicitud_id = hasta_dictaminada(como, pdf_valido)
    r = como("unidad.juridica").get(f"/api/juridico/solicitudes/{solicitud_id}")
    assert r.status_code == 200
    assert r.json()["contexto"]["dictamen_tecnico_previo"] == "procede"


def test_hu15_el_comite_ve_dictamenes_nombres_y_los_tres_listados(como, pdf_valido):
    """Mockups HU-15 y MK-15-2: técnico y jurídico por solicitud y listados con los no procedentes y su motivo."""
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido)
    hasta_factible(como, pdf_valido, usuario="solicitante5", curp="BBBB000000HDFCCC02",
                   dictamen_juridico={"resultado": "no_procedente", "motivo": "Adeudo vigente con PROBOSQUE."})
    detalle = como("direccion.general").get(f"/api/comite/convocatorias/{publicacion_id}").json()
    assert all(x["tecnico_procede"] and x["juridico_procedente"] and x["nombre"] for x in detalle["acuerdos"])
    listados = detalle["listados"]
    assert len(listados["aprobados"]) == 3 and len(listados["lista_espera"]) == 1
    assert [x["motivo"] for x in listados["no_procedentes"]] == ["Adeudo vigente con PROBOSQUE."]
