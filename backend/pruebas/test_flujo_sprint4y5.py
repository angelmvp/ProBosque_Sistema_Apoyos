"""Flujo del Sprint 4 de punta a punta, por programa: factible → puntaje → propuesta → comité → resultados.

Cada historia lleva un 403 para un rol que no le corresponde. Los criterios de aceptación de cada historia
tienen sus propias pruebas en `test_hu12_*` a `test_hu16_*`; aquí se comprueba que encadenan.
"""
import json

import pytest

from pruebas.ayudas import hasta_acta, hasta_factible, hasta_propuesta_enviada

ESPECIFICACIONES_POR_PROGRAMA = {
    "capturando_carbono": None,
    "plantaciones_sustentables": None,
    "restauracion_hidrologico_forestal": None,
}


@pytest.mark.parametrize("programa", list(ESPECIFICACIONES_POR_PROGRAMA))
def test_flujo_completo_del_sprint_4_por_programa(como, cliente, pdf_valido, programa):
    """HU-12 a HU-16 encadenadas con los roles reales y un 403 por historia."""
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido, programa=programa)

    # HU-12: Jurídica ya dictaminó a las cuatro (factibles). Un rol ajeno no puede dictaminar ni consultar.
    assert como("solicitante").post(f"/api/juridico/solicitudes/{a}/emitir", json={"resultado": "procedente"}).status_code == 403
    # HU-13 / HU-14: calcular puntaje y proponer es de Dirección.
    assert como("solicitante").post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").status_code == 403
    assert como("unidad.juridica").post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta").status_code == 403
    # HU-15: el comité lo opera solo la Secretaría Técnica.
    assert como("direccion.restauracion").put(f"/api/comite/convocatorias/{publicacion_id}/votos", json={"votos": []}).status_code == 403
    secretaria = como("direccion.general")
    from app.nucleo.tiempo import fecha_hoy
    assert secretaria.put(f"/api/comite/convocatorias/{publicacion_id}/acuerdos",
                          json={"fecha_sesion": fecha_hoy().isoformat()}).status_code == 200
    from pruebas.ayudas import registrar_votos
    registrar_votos(como, publicacion_id)
    r = secretaria.post(f"/api/comite/convocatorias/{publicacion_id}/acta/emitir")
    assert r.status_code == 200, r.text
    # Con el acta emitida, la persona solicitante ya ve su resultado.
    assert como("solicitante").get(f"/api/solicitudes/{a}").json()["estado"] == "aprobada"
    assert como("solicitante3").get(f"/api/solicitudes/{c}").json()["estado"] == "lista_espera"

    # HU-16: solo Dirección publica; lo publicado se consulta sin sesión y sin datos personales.
    assert como("unidad.juridica").post(f"/api/resultados/convocatorias/{publicacion_id}/publicar", json={}).status_code == 403
    assert cliente.get(f"/api/publico/resultados/{publicacion_id}").status_code == 404
    direccion = como("direccion.restauracion")
    assert direccion.post(f"/api/resultados/convocatorias/{publicacion_id}/publicar", json={}).status_code == 200
    publico = cliente.get(f"/api/publico/resultados/{publicacion_id}")
    assert publico.status_code == 200
    detalle = publico.json()
    assert detalle["conteos"]["aprobados"] + detalle["conteos"]["lista_espera"] == 4
    assert detalle["conteos"]["lista_espera"] >= 1
    assert "sofía" not in json.dumps(detalle, ensure_ascii=False).lower()
    assert cliente.get(f"/api/publico/resultados/{publicacion_id}/pdf").content[:4] == b"%PDF"


def test_un_no_procedente_juridico_sale_en_su_listado_sin_motivo(como, cliente, pdf_valido):
    """El flujo con un caso de cada tipo: aprobadas, lista de espera y no procedente (jurídico)."""
    publicacion_id, _ = hasta_acta(como, pdf_valido)
    hasta_factible(como, pdf_valido, usuario="solicitante5", curp="BBBB000000HDFCCC02",
                   dictamen_juridico={"resultado": "no_procedente", "motivo": "Adeudo vigente con PROBOSQUE."})
    assert como("direccion.general").post(f"/api/resultados/convocatorias/{publicacion_id}/publicar", json={}).status_code == 200
    detalle = cliente.get(f"/api/publico/resultados/{publicacion_id}").json()
    assert detalle["conteos"] == {"aprobados": 3, "lista_espera": 1, "no_procedentes": 1}
    assert "adeudo" not in json.dumps(detalle, ensure_ascii=False).lower()
