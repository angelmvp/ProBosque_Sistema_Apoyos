"""Corte del comité (2026-12-13): solo por presupuesto, con «monto autorizado para el corte» editable.

El presupuesto publicado de la convocatoria no se sobrescribe; el comité puede autorizar un monto distinto (incluso
mayor) y se recalcula qué solicitudes caben, respetando puntaje y prelación.
"""
from pruebas.ayudas import hasta_propuesta_enviada, registrar_votos

from pruebas.test_hu15_comite import _fecha, _url


def _por_solicitud(detalle):
    return {a["solicitud_id"]: a for a in detalle["acuerdos"]}


def test_el_contexto_trae_presupuesto_publicado_y_monto_autorizado_sin_cupos(como, pdf_valido):
    publicacion_id, _ = hasta_propuesta_enviada(como, pdf_valido)
    prior = como("direccion.general").get(_url(publicacion_id)).json()["priorizacion"]
    assert prior["presupuesto_publicado"] == "100000.00" and prior["monto_autorizado"] == "100000.00"
    assert prior["monto_autorizado_editado"] is False and prior["editable"] is True
    assert "cupos_maximos" not in prior


def test_subir_el_monto_autorizado_recalcula_quien_cabe_y_no_toca_el_presupuesto(como, pdf_valido):
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    antes = _por_solicitud(secretaria.get(_url(publicacion_id)).json())
    assert [antes[i]["propuesta"]["resultado"] for i in (a, b, c, d)] == [
        "asignada", "asignada", "lista_espera", "asignada"]
    r = secretaria.put(_url(publicacion_id, "/corte"), json={"monto_autorizado": "200000"})
    assert r.status_code == 200, r.text
    detalle = r.json()
    # puede superar el presupuesto original, que queda visible y sin cambios
    assert detalle["priorizacion"]["monto_autorizado"] == "200000.00"
    assert detalle["priorizacion"]["presupuesto_publicado"] == "100000.00"
    assert detalle["priorizacion"]["monto_autorizado_editado"] is True
    ahora = _por_solicitud(detalle)
    assert [ahora[i]["propuesta"]["resultado"] for i in (a, b, c, d)] == ["asignada"] * 4
    assert [ahora[i]["decision"] for i in (a, b, c, d)] == ["aprobada"] * 4
    convocatoria = como("direccion.restauracion").get("/api/priorizacion/convocatorias").json()["convocatorias"][0]
    assert convocatoria["presupuesto_total"] == "100000.00"


def test_bajar_el_monto_manda_a_lista_de_espera_respetando_puntaje(como, pdf_valido):
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido)
    detalle = como("direccion.general").put(_url(publicacion_id, "/corte"), json={"monto_autorizado": 50000}).json()
    ahora = _por_solicitud(detalle)
    # a (75 pts, 40 000) entra; las demás ya no caben en los 10 000 que quedan
    assert ahora[a]["propuesta"]["resultado"] == "asignada"
    assert [(ahora[i]["propuesta"]["resultado"], ahora[i]["propuesta"]["motivo"]) for i in (b, c, d)] == [
        ("lista_espera", "presupuesto_insuficiente")] * 3
    assert [ahora[i]["propuesta"]["orden_lista_espera"] for i in (b, c, d)] == [1, 2, 3]


def test_un_cambio_manual_del_comite_se_respeta_al_recalcular(como, pdf_valido):
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    secretaria.put(_url(publicacion_id, "/acuerdos"), json={"fecha_sesion": _fecha(), "acuerdos": [
        {"solicitud_id": d, "decision": "no_aprobada", "motivo": "Predio con litigio pendiente."}]})
    ahora = _por_solicitud(secretaria.put(_url(publicacion_id, "/corte"), json={"monto_autorizado": 200000}).json())
    assert ahora[d]["decision"] == "no_aprobada" and ahora[d]["modifica_propuesta"] is True
    assert ahora[c]["decision"] == "aprobada"


def test_el_acta_valida_contra_el_monto_autorizado_y_lo_deja_registrado(como, pdf_valido):
    publicacion_id, (a, b, c, d) = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    secretaria.put(_url(publicacion_id, "/corte"), json={"monto_autorizado": 200000})
    registrar_votos(como, publicacion_id)
    secretaria.put(_url(publicacion_id, "/acuerdos"), json={"fecha_sesion": _fecha()})
    r = secretaria.post(_url(publicacion_id, "/acta/emitir"))
    assert r.status_code == 200, r.text  # 176 000 aprobados: antes rebasaba el presupuesto publicado de 100 000
    detalle = r.json()
    assert detalle["resumen"]["monto_aprobado"] == "176000.00"
    assert detalle["priorizacion"]["monto_autorizado"] == "200000.00"
    assert detalle["priorizacion"]["presupuesto_publicado"] == "100000.00"
    # con el acta emitida el monto ya no se cambia
    assert secretaria.put(_url(publicacion_id, "/corte"), json={"monto_autorizado": 1}).status_code == 409


def test_el_monto_autorizado_no_acepta_valores_invalidos_ni_otros_roles(como, pdf_valido):
    publicacion_id, _ = hasta_propuesta_enviada(como, pdf_valido)
    secretaria = como("direccion.general")
    assert secretaria.put(_url(publicacion_id, "/corte"), json={"monto_autorizado": -5}).status_code == 422
    assert secretaria.put(_url(publicacion_id, "/corte"), json={"monto_autorizado": "mucho"}).status_code == 422
    assert secretaria.put(_url(publicacion_id, "/corte"), json={"monto_autorizado": "NaN"}).status_code == 422
    assert secretaria.put(_url(publicacion_id, "/corte"), json={"monto_autorizado": "Infinity"}).status_code == 422
    for usuario in ("solicitante", "direccion.restauracion", "unidad.juridica", "delegacion.toluca"):
        assert como(usuario).put(_url(publicacion_id, "/corte"), json={"monto_autorizado": 1}).status_code == 403


# ---------- Convocatoria cerrada: nadie solicita ni envía, pero se consulta lo ya enviado ----------
def test_despues_del_cierre_no_se_crea_ni_se_envia_pero_se_consulta_lo_enviado(como, pdf_valido):
    """Cierre (2026-12-13): con la convocatoria cerrada ya no se aplica; lo enviado, con su refrendo, sigue visible."""
    from pruebas.ayudas import hasta_pagada
    publicacion_id, solicitud_id = hasta_pagada(como, pdf_valido, "capturando_carbono", 5)
    assert como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar").status_code == 200
    solicitante = como("solicitante2")
    programas = solicitante.get("/api/solicitudes/catalogos/programas").json()
    municipios = solicitante.get("/api/solicitudes/catalogos/municipios").json()
    r = solicitante.post("/api/solicitudes", json={
        "programa_id": next(i["id"] for i in programas if i["clave"] == "capturando_carbono"),
        "municipio_id": next(i["id"] for i in municipios if i["nombre"] == "Toluca")})
    assert r.status_code == 409 and "ya cerró" in r.json()["mensaje"] and "refrendo" in r.json()["mensaje"]
    detalle = como("solicitante").get(f"/api/solicitudes/{solicitud_id}")
    assert detalle.status_code == 200 and "refrendo" in detalle.json()["datos_501"]


# ---------- Número de refrendo: se busca en registros previos ----------
def test_un_refrendo_que_no_existe_no_deja_continuar_y_uno_existente_se_precarga(como):
    from pruebas.ayudas import borrador, datos_501
    cliente, solicitud_id = borrador(como)
    refrendo = lambda folio: {"aplica": "si", "folios": [{"anio": 2025, "folio": folio}]}  # noqa: E731

    def validar(folio):
        r = cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_501": {**datos_501(), "refrendo": refrendo(folio)}})
        assert r.status_code == 200, r.text
        return cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/1/validar")

    malo = validar("REF-NO-EXISTE")
    assert malo.status_code == 422 and any("no existe" in c["mensaje"] for c in malo.json()["campos"])
    assert validar("REF-2025-0001").status_code == 200
    # búsqueda con precarga de datos
    r = cliente.post(f"/api/solicitudes/{solicitud_id}/refrendo/buscar", json={"anio": 2025, "folio": "ref-2025-0001"})
    assert r.status_code == 200 and r.json()["predio"] == "Predio El Roble" and r.json()["superficie_ha"] == "5.000"
    # un folio que existe pero es de otra persona se trata igual que si no existiera (con la CURP ya capturada)
    cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_502": {"curp": "AAAA000000HDFBBB01"}})
    r = cliente.post(f"/api/solicitudes/{solicitud_id}/refrendo/buscar", json={"anio": 2025, "folio": "REF-2025-0002"})
    assert r.status_code == 404 and "no existe" in r.json()["mensaje"]


# ---------- Firma del contrato con botón ----------
def test_firmar_con_boton_incrusta_nombre_y_fecha_sin_subir_archivo(como, pdf_valido):
    from pruebas.ayudas import contrato_hasta_liberado, hasta_contratada  # noqa: F401
    from pruebas.test_entrega2 import PS
    from pruebas.ayudas import hasta_aprobada
    _, solicitud_id = hasta_aprobada(como, pdf_valido, PS, 5)
    contrato_id = contrato_hasta_liberado(como, solicitud_id)
    otro = como("solicitante2").post(f"/api/contratos/{contrato_id}/firmar")
    assert otro.status_code in (403, 404)
    r = como("solicitante").post(f"/api/contratos/{contrato_id}/firmar")
    assert r.status_code == 200, r.text
    assert r.json()["estado"] == "firma_cargada" and r.json()["firma_aplicada_en"] and r.json()["tiene_firmado"]
    assert como("solicitante").post(f"/api/contratos/{contrato_id}/firmar").status_code == 409  # una sola vez
    pdf = como("delegacion.toluca").get(f"/api/contratos/{contrato_id}/archivo-firmado")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    assert como("delegacion.toluca").post(f"/api/contratos/{contrato_id}/validar-firma",
                                          json={"aceptar": True}).status_code == 200


# ---------- Nómina por lote (FIFO), transferencia y confirmación de recepción ----------
def test_la_nomina_paga_por_transferencia_en_orden_de_solicitud_y_la_persona_confirma(como, pdf_valido):
    from pruebas.ayudas import hasta_verificada
    from pruebas.test_entrega2 import PS, _clabe
    _, solicitud_id, ministraciones = hasta_verificada(como, pdf_valido, PS, 5)
    ultima = next(m for m in ministraciones if m["condicion"] == "verificacion")
    como("direccion.restauracion").post(f"/api/pagos/ministraciones/{ultima['id']}/solicitar")
    finanzas = como("finanzas")
    antes = finanzas.get("/api/pagos/nomina").json()
    # sin CLABE registrada no entra al lote y se dice por qué
    assert antes["elegibles"] == [] and "CLABE" in antes["omitidas"][0]["motivo"]
    r = como("solicitante").put(f"/api/contratos/mio/{solicitud_id}/datos-bancarios", data={
        "titular": "Sofía Prueba Ejemplo", "banco": "BBVA México", "clabe": _clabe()})
    assert r.status_code == 200, r.text
    nomina = finanzas.get("/api/pagos/nomina").json()
    assert [f["solicitud_id"] for f in nomina["elegibles"]] == [solicitud_id] and nomina["omitidas"] == []
    r = finanzas.post("/api/pagos/nomina/procesar")
    assert r.status_code == 200, r.text
    lote = r.json()
    assert lote["lote"].startswith("NOM-") and len(lote["pagados"]) == 1 and lote["elegibles"] == []
    pago_id = lote["pagados"][0]
    detalle = finanzas.get(f"/api/pagos/solicitudes/{pago_id}").json()
    assert detalle["pago"]["medio"] == "deposito" and detalle["pago"]["lote"] == lote["lote"]
    assert detalle["pago"]["recepcion_confirmada_en"] is None
    assert como("solicitante2").post(f"/api/pagos/solicitudes/{pago_id}/confirmar-recepcion").status_code in (403, 404)
    acuse = como("solicitante").post(f"/api/pagos/solicitudes/{pago_id}/confirmar-recepcion")
    assert acuse.status_code == 200 and "confirmó haber recibido" in acuse.json()["texto"]
    assert como("direccion.general").post("/api/pagos/nomina/procesar").status_code == 403


# ---------- HU-21 en dos etapas ----------
def test_hu21_primero_visita_el_tecnico_y_luego_resuelve_la_delegacion(como, pdf_valido):
    from pruebas.ayudas import hasta_contratada, calcular_apoyo
    from pruebas.test_entrega2 import PS
    _, solicitud_id, _ = hasta_contratada(como, pdf_valido, PS, 5)
    delegacion, tecnico = como("delegacion.toluca"), como("tecnico.campo")
    ruta = f"/api/cumplimiento/solicitudes/{solicitud_id}"
    # sin visita del técnico la Delegación no puede resolver, y no hay reporte duplicado
    r = delegacion.post(f"{ruta}/verificacion", json={"observaciones": "x"})
    assert r.status_code == 409 and "visita" in r.json()["mensaje"]
    assert delegacion.post(f"{ruta}/visita", json={"porcentaje_cumplimiento": "100"}).status_code == 403
    v = tecnico.post(f"{ruta}/visita", json={"porcentaje_cumplimiento": "40", "observaciones": "Faltan áreas por plantar."})
    assert v.status_code == 201 and v.json()["tiene_acuse"]
    assert como("solicitante").get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "contratada"
    consulta = delegacion.get(ruta).json()
    assert consulta["visita"]["porcentaje_cumplimiento"] == "40.00" and consulta["verificacion"] is None
    # la resolución de la Delegación fija el estado final (PS exige 100 %): no cumple
    r = delegacion.post(f"{ruta}/verificacion", json={"observaciones": "Se confirma el reporte."})
    assert r.status_code == 201 and r.json()["cumple"] is False and r.json()["porcentaje_cumplimiento"] == "40.00"
    assert como("solicitante").get(f"/api/solicitudes/{solicitud_id}").json()["estado"] == "posible_incumplimiento"


def test_el_pasaporte_se_acepta_como_identificacion_y_la_curp_no(como):
    from pruebas.ayudas import borrador, datos_502
    cliente, solicitud_id = borrador(como)

    def validar(tipo, folio):
        r = cliente.put(f"/api/solicitudes/{solicitud_id}", json={"datos_502": {
            **datos_502(), "tipo_identificacion": tipo, "folio_identificacion": folio}})
        return r.status_code, [c["mensaje"] for c in r.json().get("campos", [])] if r.status_code == 422 else []

    assert validar("Pasaporte", "G12345678") == (200, [])
    assert validar("Pasaporte", "12")[0] == 422
    codigo, mensajes = validar("CURP", "AAAA000000HDFBBB01")
    assert codigo == 422 and "no es una identificación oficial" in mensajes[0]


# ---------- HU-26: condiciones de cierre ----------
def test_hu26_ca2_no_se_cierra_con_solicitudes_sin_concluir(como, pdf_valido):
    """HU-26-CA-2 (2026-12-13). Una solicitud verificada, sin pagar, bloquea el cierre y el mensaje la nombra."""
    from pruebas.ayudas import hasta_verificada
    publicacion_id, solicitud_id, _ = hasta_verificada(como, pdf_valido, "capturando_carbono", 5)
    contexto = como("direccion.general").get(f"/api/cierre/convocatorias/{publicacion_id}").json()
    assert any("Sigue en trámite" in b["motivo"] for b in contexto["bloqueos"])
    r = como("direccion.general").post(f"/api/cierre/convocatorias/{publicacion_id}/cerrar")
    assert r.status_code == 409 and "Sigue en trámite" in r.json()["mensaje"]


# ---------- Expediente: constancia y minutas por paso ----------
def test_expediente_tiene_constancia_de_aprobacion_y_minutas_por_paso(como, pdf_valido):
    """Expediente (2026-12-13). Al aprobar queda la constancia; cada paso deja su minuta."""
    from pruebas.ayudas import hasta_pagada
    _, solicitud_id = hasta_pagada(como, pdf_valido, "capturando_carbono", 5)
    director = como("direccion.general")
    expediente = next(e for e in director.get("/api/expedientes").json()
                      if director.get(f"/api/expedientes/{e['id']}").json()["solicitud_id"] == solicitud_id)
    docs = director.get(f"/api/expedientes/{expediente['id']}").json()["documentos"]
    tipos = {d["tipo"] for d in docs}
    assert "constancia_aprobacion" in tipos
    for minuta in ("minuta_comite", "minuta_visita", "minuta_dictamen_tecnico", "minuta_dictamen_juridico",
                   "minuta_contrato"):
        assert minuta in tipos, minuta
    constancia = next(d for d in docs if d["tipo"] == "constancia_aprobacion")
    assert director.get(constancia["url"]).content[:4] == b"%PDF"


# ---------- Padrón y marca de beneficiaria ----------
def test_padron_pdf_lista_solo_a_quienes_recibieron_el_apoyo_con_nombre_censurado(como, pdf_valido):
    """Cierre (2026-12-13). El padrón trae a quien ya recibió el apoyo; la consulta la marca como beneficiaria."""
    from pruebas.ayudas import hasta_pagada
    publicacion_id, solicitud_id = hasta_pagada(como, pdf_valido, "capturando_carbono", 5)
    director = como("direccion.general")
    r = director.get(f"/api/cierre/convocatorias/{publicacion_id}/padron")
    assert r.status_code == 200 and r.content[:4] == b"%PDF"
    assert b"Personas beneficiarias: 1" in r.content
    assert como("finanzas").get(f"/api/cierre/convocatorias/{publicacion_id}/padron").status_code == 403
    consulta = como("solicitante").get("/api/solicitudes/resultado", params={"folio": _folio(como, solicitud_id)})
    assert consulta.json()["beneficiaria"] is True


def _folio(como, solicitud_id):
    director = como("direccion.general")
    for e in director.get("/api/expedientes").json():
        if director.get(f"/api/expedientes/{e['id']}").json()["solicitud_id"] == solicitud_id:
            return e["folio"]


# ---------- Catálogo de municipios ----------
def test_catalogo_de_municipios_trae_los_125_del_estado(como):
    """Catálogo (2026-12-13). Los 125 municipios, sin repetidos, incluidos Cuautitlán y Cuautitlán Izcalli."""
    municipios = como("solicitante").get("/api/solicitudes/catalogos/municipios").json()
    nombres = [m["nombre"] for m in municipios]
    assert len(nombres) == 125 and len(set(nombres)) == 125
    assert {"Cuautitlán", "Cuautitlán Izcalli", "Ecatepec de Morelos", "Zinacantepec"} <= set(nombres)
