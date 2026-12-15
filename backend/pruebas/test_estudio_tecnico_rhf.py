"""Estudio técnico por tercero de RHF: lo sube la persona solicitante y lo revisa el técnico."""
import io

from app.nucleo import base_datos
from app.servicios.solicitudes.modelos import Solicitud
from pruebas.ayudas import borrador

RHF = "restauracion_hidrologico_forestal"
PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF"


def _estado(solicitud_id: int, estado: str) -> None:
    sesion = base_datos.nueva_sesion()
    try:
        sesion.get(Solicitud, solicitud_id).estado = estado
        sesion.commit()
    finally:
        sesion.close()


def _subir(cliente, solicitud_id):
    return cliente.post(f"/api/estudios-tecnicos/solicitud/{solicitud_id}", data={
        "responsable": "Consultora Forestal SA", "fecha_estudio": "2026-11-30", "resumen": "Apto"},
        files={"archivo": ("estudio.pdf", io.BytesIO(PDF), "application/pdf")})


def test_el_solicitante_sube_y_el_tecnico_revisa(como):
    solicitante, sid = borrador(como, RHF)
    assert _subir(solicitante, sid).status_code == 422  # aún no hay contrato firmado
    _estado(sid, "contratada")
    assert solicitante.get("/api/estudios-tecnicos/solicitudes").json()["solicitudes"][0]["solicitud_id"] == sid
    subido = _subir(solicitante, sid)
    assert subido.status_code == 200, subido.text
    eid = subido.json()["id"]
    assert subido.json()["estado"] == "pendiente_direccion"
    assert solicitante.post(f"/api/estudios-tecnicos/{eid}/revision", json={"aprobado": True}).status_code == 403
    tecnico = como("tecnico.campo")
    assert tecnico.post(f"/api/estudios-tecnicos/{eid}/validar").status_code == 403
    assert tecnico.post(f"/api/estudios-tecnicos/{eid}/revision", json={"aprobado": True}).status_code == 422
    direccion = como("direccion.restauracion")
    assert direccion.post(f"/api/estudios-tecnicos/{eid}/validar").json()["estado"] == "pendiente"
    assert direccion.post(f"/api/estudios-tecnicos/{eid}/validar").status_code == 422
    assert tecnico.post(f"/api/estudios-tecnicos/{eid}/revision", json={"aprobado": False}).status_code == 422
    assert tecnico.get(f"/api/estudios-tecnicos/{eid}/archivo").status_code == 200
    ok = tecnico.post(f"/api/estudios-tecnicos/{eid}/revision", json={"aprobado": True})
    assert ok.json()["estado"] == "aprobado"
    assert tecnico.post(f"/api/estudios-tecnicos/{eid}/revision", json={"aprobado": True}).status_code == 422


def test_otra_persona_no_ve_ni_sube_el_estudio_ajeno(como):
    _, sid = borrador(como, RHF)
    _estado(sid, "contratada")
    ajena = como("solicitante2")
    assert _subir(ajena, sid).status_code == 404
    assert ajena.get(f"/api/estudios-tecnicos/solicitud/{sid}").status_code == 404
