"""Pruebas de aceptación de HU-04 a HU-07 (solicitud en línea y recepción)."""
import io
from datetime import date, timedelta

from pruebas.ayudas import borrador, completar, datos_501, datos_502, publicar_si_falta  # noqa: F401


def test_hu04_ca1_crea_borrador_con_prefolio_y_conserva_datos(como):
    """HU-04-CA-1: el borrador se guarda con fecha, hora y PREFOLIO (PRE-CC2026-01)."""
    cliente, solicitud_id = borrador(como)
    respuesta = cliente.get(f"/api/solicitudes/{solicitud_id}")
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "borrador"
    assert cuerpo["folio"] is None
    assert cuerpo["prefolio"] == f"PRE-CC{date.today().year}-01"
    assert cuerpo["creada_en"]
    assert cuerpo["convocatoria"]["titulo"]


def test_hu04_ca2_valida_y_devuelve_errores_por_campo(como):
    """HU-04-CA-2: errores de CURP y campos se devuelven en el contrato 422."""
    cliente, solicitud_id = borrador(como)
    respuesta = cliente.put(f"/api/solicitudes/{solicitud_id}", json={
        "datos_502": {"curp": "corta", "codigo_postal": "x", "telefono_celular": "1"},
    })
    assert respuesta.status_code == 422
    assert respuesta.json()["codigo"] == "datos_invalidos"
    assert {campo["campo"] for campo in respuesta.json()["campos"]} == {
        "datos_502.curp", "datos_502.codigo_postal", "datos_502.telefono_celular",
    }


def test_hu04_ca2_valida_solicitud_unica(como):
    """HU-04-CA-2: la solicitud única requiere persona, superficie y declaratoria."""
    cliente, solicitud_id = borrador(como)
    respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar")
    assert respuesta.status_code == 422
    campos = {item["campo"] for item in respuesta.json()["campos"]}
    assert "datos_501.superficie_total" in campos
    assert "datos_501.declaratoria_no_litigio" in campos


def test_hu05_ca1_muestra_checklist_condicional(como):
    """HU-05-CA-1: el checklist es sensible al programa y tipo de persona."""
    cliente, solicitud_id = borrador(como)
    cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_501": datos_501("nucleo_agrario")})
    requisitos = cliente.get(f"/api/solicitudes/{solicitud_id}/requisitos").json()
    por_clave = {item["clave"]: item for item in requisitos}
    assert por_clave["acta_incorporacion"]["aplica"] is True
    assert por_clave["acta_representacion"]["aplica"] is True
    assert por_clave["constitucion"]["aplica"] is False
    assert por_clave["registro_plantacion"]["aplica"] is True


def test_hu05_ca1_ps_pide_registro_solo_con_mantenimiento_navideno(como):
    """HU-05-CA-1: en Plantaciones Sustentables el registro de plantación depende del mantenimiento navideño."""
    cliente, solicitud_id = borrador(como, "plantaciones_sustentables")
    for concepto, aplica in (("ps_navidena", False), ("ps_mantenimiento_navidena", True)):
        datos = {**datos_501(), "superficies": {concepto: "5"}}
        assert cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_501": datos}).status_code == 200
        requisitos = cliente.get(f"/api/solicitudes/{solicitud_id}/requisitos").json()
        assert {item["clave"]: item for item in requisitos}["registro_plantacion"]["aplica"] is aplica


def test_hu05_ca2_bloquea_envio_incompleto_y_nombra_faltantes(como):
    """HU-05-CA-2: una solicitud incompleta puede guardarse, pero no enviarse; nombra lo que falta."""
    cliente, solicitud_id = borrador(como)
    cliente.put(f"/api/solicitudes/{solicitud_id}", json={
        "datos_501": datos_501(), "datos_502": datos_502(), "aviso_privacidad": True})
    respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/enviar")
    assert respuesta.status_code == 422
    assert any("Identificación oficial" in item["mensaje"] for item in respuesta.json()["campos"])


def test_documento_502_solo_se_entrega_al_completar_y_validar(como):
    cliente, solicitud_id = borrador(como)
    cliente.put(f"/api/solicitudes/{solicitud_id}", json={
        "datos_502": {"curp": "AAAA000000HDFBBB01"}, "aviso_privacidad": True,
    })
    requisitos = cliente.get(f"/api/solicitudes/{solicitud_id}/requisitos").json()
    assert next(item for item in requisitos if item["clave"] == "registro_502")["entregado"] is False

    cliente.put(f"/api/solicitudes/{solicitud_id}", json={
        "datos_502": datos_502(), "aviso_privacidad": True,
    })
    assert cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/2/validar").status_code == 200
    requisitos = cliente.get(f"/api/solicitudes/{solicitud_id}/requisitos").json()
    assert next(item for item in requisitos if item["clave"] == "registro_502")["entregado"] is True


def test_documentos_solicitud_rechazan_docx_y_firmas_invalidas(como):
    cliente, solicitud_id = borrador(como)
    respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/documentos",
                             data={"requisito": "identificacion"},
                             files={"archivo": ("identificacion.docx", io.BytesIO(b"no docx"),
                                                "application/vnd.openxmlformats-officedocument.wordprocessingml.document")})
    assert respuesta.status_code == 422
    assert "PDF, JPG y PNG" in respuesta.json()["mensaje"]

    respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/documentos",
                             data={"requisito": "identificacion"},
                             files={"archivo": ("identificacion.pdf", io.BytesIO(b"no pdf"), "application/pdf")})
    assert respuesta.status_code == 422
    assert "firma PDF" in respuesta.json()["mensaje"]


def test_hu06_ca1_envia_y_fija_fecha(como, pdf_valido):
    """HU-06-CA-1: enviar registra la fecha y cambia el estado."""
    cliente, solicitud_id = borrador(como)
    completar(cliente, solicitud_id, pdf_valido)
    respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/enviar")
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "enviada"
    assert respuesta.json()["enviada_en"]


def test_hu06_ca2_no_envia_con_faltantes(como):
    """HU-06-CA-2: los requisitos pendientes impiden el envío."""
    cliente, solicitud_id = borrador(como)
    respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/enviar")
    assert respuesta.status_code == 422
    assert respuesta.json()["campos"]


def test_hu07_ca1_filtra_por_delegacion(como, pdf_valido):
    """HU-07-CA-1: la delegación solo puede recibir solicitudes de su región."""
    cliente, solicitud_id = borrador(como, municipio_nombre="Acambay")
    completar(cliente, solicitud_id, pdf_valido, municipio="Acambay")
    assert cliente.post(f"/api/solicitudes/{solicitud_id}/enviar").status_code == 200
    delegacion = como("delegacion.toluca")
    assert delegacion.get(f"/api/recepcion/solicitudes/{solicitud_id}").status_code == 403
