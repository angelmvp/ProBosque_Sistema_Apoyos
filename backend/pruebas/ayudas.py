"""Ayudas compartidas por las pruebas de solicitudes, recepción y expedientes."""
import io
from datetime import date, timedelta


def publicar_si_falta(como, programa="capturando_carbono", pdf: bytes | None = None,
                      priorizacion: dict | None = None):
    """Garantiza una convocatoria vigente del programa (solo se puede solicitar con una vigente).
    `priorizacion` agrega `presupuesto_total` y `tarifa_por_ha` al crearla."""
    from app.semillas.pdf_demo import generar_pdf
    director = como("direccion.general")
    for pub in director.get("/api/publicaciones").json():
        if pub["programa_clave"] == programa and pub["estado"] == "vigente":
            return pub
    hoy = date.today()
    respuesta = director.post("/api/publicaciones", data={
        "programa": programa, "titulo": f"Convocatoria de prueba {programa}", "accion": "publicar",
        "vigencia_inicio": (hoy - timedelta(days=5)).isoformat(),
        "vigencia_fin": (hoy + timedelta(days=30)).isoformat(),
        **{k: str(v) for k, v in (priorizacion or {}).items()},
    }, files={"archivo": ("convocatoria.pdf", io.BytesIO(pdf or generar_pdf("Prueba", ["x"])),
                          "application/pdf")})
    assert respuesta.status_code == 201, respuesta.text
    return respuesta.json()


def borrador(como, programa="capturando_carbono", municipio_nombre="Toluca", usuario="solicitante",
             priorizacion: dict | None = None):
    publicar_si_falta(como, programa, priorizacion=priorizacion)
    cliente = como(usuario)
    programas = cliente.get("/api/solicitudes/catalogos/programas").json()
    municipios = cliente.get("/api/solicitudes/catalogos/municipios").json()
    programa_id = next(item["id"] for item in programas if item["clave"] == programa)
    municipio = next(item for item in municipios if item["nombre"] == municipio_nombre)
    respuesta = cliente.post("/api/solicitudes", json={
        "programa_id": programa_id, "municipio_id": municipio["id"],
    })
    assert respuesta.status_code == 201, respuesta.text
    return cliente, respuesta.json()["id"]


# Concepto de superficie y documento propio de cada programa, para los flujos completos.
CONCEPTO = {"capturando_carbono": "cc_reforestacion", "plantaciones_sustentables": "ps_maderable",
            "restauracion_hidrologico_forestal": "rhf_modalidad_uno"}
DOCUMENTO_PROGRAMA = {"capturando_carbono": "registro_plantacion", "restauracion_hidrologico_forestal": "proyecto_rhf"}


def datos_501(tipo_persona="propietario", superficies=None, grupos=None, hectareas=None, programa=None):
    return {
        "tipo_persona": tipo_persona,
        "denominacion": "Comunidad de prueba" if tipo_persona in ("nucleo_agrario", "sociedad") else "",
        "personas": {"solicitante": {"nombre": "Sofía", "primer_apellido": "Prueba"}},
        "grupos": grupos or ["Ninguno"],
        "predio_nombre": "Predio de prueba",
        "poblacion_localidad": "Localidad de prueba",
        "superficie_total": str(hectareas if hectareas is not None else 5),
        "superficies": superficies if superficies is not None else {
            CONCEPTO.get(programa, "cc_reforestacion"): str(hectareas if hectareas is not None else 5)},
        "declaratoria_no_litigio": True,
    }


def datos_502(municipio="Toluca", curp="AAAA000000HDFBBB01"):
    return {
        "primer_apellido": "Prueba", "segundo_apellido": "Ejemplo", "nombres": "Sofía",
        "fecha_nacimiento": "1980-01-02", "sexo": "M", "estado_civil": "Soltera",
        "grado_estudios": "Licenciatura", "tipo_identificacion": "INE",
        "folio_identificacion": "PRGRJN84031515H400", "nacionalidad": "Mexicana",
        "entidad_nacimiento": "Estado de México", "curp": curp,
        "telefono_celular": "5512345678", "correo_electronico": "solicitante@probosque.test",
        "calle": "Calle de prueba", "numero_exterior": "10", "colonia": "Centro",
        "localidad": "Toluca", "municipio": municipio, "entidad": "Estado de México",
        "codigo_postal": "52140",
    }


def completar(cliente, solicitud_id, pdf, municipio="Toluca", programa="capturando_carbono",
              curp="AAAA000000HDFBBB01", hectareas=None, grupos=None):
    respuesta = cliente.put(f"/api/solicitudes/{solicitud_id}", json={
        "datos_501": datos_501(hectareas=hectareas, grupos=grupos, programa=programa),
        "datos_502": datos_502(municipio, curp), "aviso_privacidad": True,
    })
    assert respuesta.status_code == 200, respuesta.text
    documentos = ("identificacion", "curp", "propiedad") + (
        (DOCUMENTO_PROGRAMA[programa],) if programa in DOCUMENTO_PROGRAMA else ())
    for requisito in documentos:
        respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/documentos",
                                 data={"requisito": requisito},
                                 files={"archivo": ("documento.pdf", io.BytesIO(pdf), "application/pdf")})
        assert respuesta.status_code == 200, respuesta.text
    assert cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/2/validar").status_code == 200


def enviar(cliente, solicitud_id, pdf, **datos):
    completar(cliente, solicitud_id, pdf, **datos)
    respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/enviar")
    assert respuesta.status_code == 200, respuesta.text
    return respuesta.json()


def revisar_todo(delegacion, solicitud_id, resultado="cumple", observacion=""):
    detalle = delegacion.get(f"/api/recepcion/solicitudes/{solicitud_id}").json()
    for documento in detalle["documentos"]:
        if documento["aplica"] and documento["archivo_id"] and documento["clave"] != "registro_502":
            r = delegacion.put(
                f"/api/recepcion/solicitudes/{solicitud_id}/documentos/{documento['clave']}/revision",
                json={"resultado": resultado, "observacion": observacion})
            assert r.status_code == 200, r.text


# ---------- flujos con varios roles (sin atajos en la base) ----------
FOTO = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def cuadro(hectareas: float, lat=19.29, lon=-99.65):
    """Vértices de un cuadrado de la superficie pedida (aprox.)."""
    import math
    lado = math.sqrt(hectareas * 10_000)
    dlat = lado / 111_195
    dlon = lado / (111_195 * math.cos(math.radians(lat)))
    return [{"lat": lat, "lon": lon}, {"lat": lat, "lon": lon + dlon},
            {"lat": lat + dlat, "lon": lon + dlon}, {"lat": lat + dlat, "lon": lon}]


def hasta_recibida(como, pdf, programa="capturando_carbono", usuario="solicitante", hectareas=None,
                   grupos=None, curp="AAAA000000HDFBBB01", priorizacion=None):
    """Solicitante → envío → Delegación revisa y recibe (folio). Devuelve (cliente, solicitud_id)."""
    cliente, solicitud_id = borrador(como, programa, usuario=usuario, priorizacion=priorizacion)
    enviar(cliente, solicitud_id, pdf, programa=programa, hectareas=hectareas, grupos=grupos, curp=curp)
    delegacion = como("delegacion.toluca")
    revisar_todo(delegacion, solicitud_id)
    r = delegacion.post(f"/api/recepcion/solicitudes/{solicitud_id}/recibir", json={})
    assert r.status_code == 200, r.text
    return cliente, solicitud_id


def visita_asignada(como, solicitud_id):
    """Visita pendiente de la solicitud en la cola: (id, usuario del técnico asignado)."""
    visita = next(v for v in como("coordinador.tecnico").get("/api/visitas").json()
                  if v["solicitud_id"] == solicitud_id and v["estado"] == "programada")
    return visita["id"], visita["tecnico_correo"].split("@")[0]


def hasta_visita_y_poligono(como, solicitud_id, hectareas=5):
    """La visita se asignó sola al recibir (cola FIFO); su técnico la cierra y captura el polígono."""
    visita_id, usuario_tecnico = visita_asignada(como, solicitud_id)
    tecnico = como(usuario_tecnico)
    tecnico.put(f"/api/visitas/{visita_id}/diagnostico", json={"cobertura": "Media", "accesibilidad": "Buena"})
    tecnico.post(f"/api/visitas/{visita_id}/evidencias",
                 files={"archivo": ("foto.png", io.BytesIO(FOTO), "image/png")})
    assert tecnico.post(f"/api/visitas/{visita_id}/cerrar").status_code == 200
    r = tecnico.put(f"/api/poligonos/solicitudes/{solicitud_id}", json={"vertices": cuadro(hectareas)})
    assert r.status_code == 200, r.text
    validar_poligono(como, solicitud_id)


VALIDACION_OK = {"decision": "validar", "zona_correcta": True, "trazo_correcto": True}


def validar_poligono(como, solicitud_id):
    """HU-10.5: la Delegación valida el polígono para que pase al dictamen técnico."""
    r = como("delegacion.toluca").post(f"/api/poligonos/solicitudes/{solicitud_id}/validacion", json=VALIDACION_OK)
    assert r.status_code == 200, r.text


DICTAMEN_TECNICO = {"criterios": {"zona_elegible": True, "vegetacion_acorde": True},
                    "resultado": "procede", "fundamento": "Cumple los criterios técnicos de las reglas de operación."}


def hasta_dictaminada(como, pdf, programa="capturando_carbono", usuario="solicitante", hectareas=5,
                      grupos=None, curp="AAAA000000HDFBBB01", viabilidad=None, priorizacion=None):
    """Hasta el dictamen técnico favorable (con las casillas D10 de `viabilidad`)."""
    cliente, solicitud_id = hasta_recibida(como, pdf, programa, usuario, hectareas, grupos, curp, priorizacion)
    hasta_visita_y_poligono(como, solicitud_id, hectareas)
    entrada = {**DICTAMEN_TECNICO, "criterios": {**DICTAMEN_TECNICO["criterios"], **(viabilidad or {})}}
    r = como("tecnico.dictaminador").post(f"/api/dictamenes/solicitudes/{solicitud_id}/emitir", json=entrada)
    assert r.status_code == 200, r.text
    return cliente, solicitud_id


DICTAMEN_JURIDICO = {"resultado": "procedente", "motivo": "Documentación legal completa y sin impedimentos.",
                     "acredita_propiedad": True, "identidad_coincide": True,
                     "representacion_acreditada": True, "sin_controversia": True}


def hasta_factible(como, pdf, dictamen_juridico=None, **kwargs):
    """Hasta el dictamen jurídico procedente (Unidad Jurídica). Devuelve (cliente, solicitud_id)."""
    cliente, solicitud_id = hasta_dictaminada(como, pdf, **kwargs)
    r = como("unidad.juridica").post(f"/api/juridico/solicitudes/{solicitud_id}/emitir",
                                     json={**DICTAMEN_JURIDICO, **(dictamen_juridico or {})})
    assert r.status_code == 200, r.text
    return cliente, solicitud_id


# Cuatro solicitantes con puntajes 75, 70, 55 y 30 y montos de 40k, 16k, 80k y 40k (tarifa de 8,000/ha).
ESPECIFICACIONES = (("solicitante", 5, {"zona_prioritaria": True, "sin_sobreposicion": True, "primera_vez": True}),
                    ("solicitante2", 2, {"zona_prioritaria": True, "sin_sobreposicion": True, "primera_vez": True}),
                    ("solicitante3", 10, {"zona_prioritaria": True}),
                    ("solicitante4", 5, {}))
PRIORIZACION_DEMO = {"presupuesto_total": "100000", "tarifa_por_ha": "8000"}


def hasta_propuesta_enviada(como, pdf, programa="capturando_carbono", especificaciones=ESPECIFICACIONES,
                            priorizacion=None, dictamen_juridico=None):
    """Factibles de varias personas → puntaje → propuesta → envío al comité.
    Devuelve `(publicacion_id, [solicitud_id, ...])` en el orden de las especificaciones."""
    ids = []
    for usuario, hectareas, viabilidad in especificaciones:
        _, solicitud_id = hasta_factible(como, pdf, programa=programa, usuario=usuario, hectareas=hectareas,
                                         viabilidad=viabilidad, priorizacion=priorizacion or PRIORIZACION_DEMO,
                                         dictamen_juridico=dictamen_juridico)
        ids.append(solicitud_id)
    direccion = como("direccion.restauracion")
    publicacion_id = next(c["id"] for c in direccion.get("/api/priorizacion/convocatorias").json()["convocatorias"]
                          if c["programa_clave"] == programa)
    r = direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta")
    assert r.status_code == 200, r.text
    r = direccion.post(f"/api/priorizacion/convocatorias/{publicacion_id}/propuesta/enviar")
    assert r.status_code == 200, r.text
    return publicacion_id, ids


def registrar_votos(como, publicacion_id, a_favor=5, en_contra=0, abstenciones=0, ausentes=0):
    """La Secretaría Técnica captura asistencia y votos de los integrantes ficticios."""
    secretaria = como("direccion.general")
    integrantes = secretaria.get(f"/api/comite/convocatorias/{publicacion_id}").json()["integrantes"]
    votos = (["a_favor"] * a_favor + ["en_contra"] * en_contra + ["abstencion"] * abstenciones)
    entrada = [{"integrante_id": i["id"], "presente": True, "voto": votos[n]} for n, i in
               enumerate(integrantes[:len(votos)])]
    entrada += [{"integrante_id": i["id"], "presente": False, "voto": None} for i in integrantes[len(votos):]]
    assert len(entrada) == len(integrantes) and ausentes <= len(integrantes) - len(votos)
    r = secretaria.put(f"/api/comite/convocatorias/{publicacion_id}/votos", json={"votos": entrada})
    assert r.status_code == 200, r.text
    return r.json()


def hasta_acta(como, pdf, acuerdos=None, **kwargs):
    """Hasta el acta emitida. `acuerdos` = lista de {solicitud_id, decision, motivo} que cambian la propuesta."""
    from app.nucleo.tiempo import fecha_hoy
    publicacion_id, ids = hasta_propuesta_enviada(como, pdf, **kwargs)
    secretaria = como("direccion.general")
    r = secretaria.put(f"/api/comite/convocatorias/{publicacion_id}/acuerdos", json={
        "fecha_sesion": fecha_hoy().isoformat(), "acuerdos": acuerdos or []})
    assert r.status_code == 200, r.text
    registrar_votos(como, publicacion_id)
    r = secretaria.post(f"/api/comite/convocatorias/{publicacion_id}/acta/emitir")
    assert r.status_code == 200, r.text
    return publicacion_id, ids


# ---------- ciclo de vida completo (3 programas completos) ----------
PRIORIZACION_CICLO = {"presupuesto_total": "1000000", "tarifa_por_ha": "8000"}
VIABILIDAD_CICLO = {"zona_prioritaria": True, "sin_sobreposicion": True, "primera_vez": True}


def marcar_actividades(direccion, contrato):
    """Marca toda la lista de actividades del contrato."""
    claves = [a["clave"] for g in contrato["actividades_opciones"] for a in g["actividades"]]
    r = direccion.put(f"/api/contratos/{contrato['id']}", json={"actividades": claves})
    assert r.status_code == 200, r.text


def _pdf(contenido: bytes):
    return {"archivo": ("documento.pdf", io.BytesIO(contenido), "application/pdf")}


def hasta_aprobada(como, pdf, programa="capturando_carbono", hectareas=5, usuario="solicitante"):
    """Una persona llega hasta el acta del comité (aprobada). Devuelve `(publicacion_id, solicitud_id)`."""
    publicacion_id, ids = hasta_acta(
        como, pdf, programa=programa, priorizacion=PRIORIZACION_CICLO,
        especificaciones=((usuario, hectareas, VIABILIDAD_CICLO),))
    return publicacion_id, ids[0]


def contrato_hasta_liberado(como, solicitud_id, observar_primero=False):
    """Dirección elabora y envía; Jurídica (observa y luego) libera. Devuelve el id del contrato."""
    direccion = como("direccion.restauracion")
    r = direccion.post(f"/api/contratos/solicitudes/{solicitud_id}", json={})
    assert r.status_code == 201, r.text
    contrato_id = r.json()["id"]
    marcar_actividades(direccion, r.json())
    juridica = como("unidad.juridica")
    if observar_primero:
        assert direccion.post(f"/api/contratos/{contrato_id}/enviar").status_code == 200
        r = juridica.post(f"/api/contratos/{contrato_id}/observar", json={"observaciones": "Falta precisar plazos."})
        assert r.status_code == 200, r.text
    r = direccion.post(f"/api/contratos/{contrato_id}/enviar")
    assert r.status_code == 200, r.text
    r = juridica.post(f"/api/contratos/{contrato_id}/liberar")
    assert r.status_code == 200, r.text
    return contrato_id


def hasta_contratada(como, pdf, programa="capturando_carbono", hectareas=5, usuario="solicitante",
                     observar_primero=False):
    """Hasta el contrato firmado y validado. Devuelve `(publicacion_id, solicitud_id, contrato_id)`."""
    publicacion_id, solicitud_id = hasta_aprobada(como, pdf, programa, hectareas, usuario)
    contrato_id = contrato_hasta_liberado(como, solicitud_id, observar_primero)
    r = como(usuario).post(f"/api/contratos/{contrato_id}/firmado", files=_pdf(pdf))
    assert r.status_code == 200, r.text
    r = como("delegacion.toluca").post(f"/api/contratos/{contrato_id}/validar-firma", json={"aceptar": True})
    assert r.status_code == 200, r.text
    return publicacion_id, solicitud_id, contrato_id


def calcular_apoyo(como, solicitud_id):
    """Finanzas calcula el apoyo. Devuelve el JSON con las ministraciones."""
    r = como("finanzas").post(f"/api/apoyos/solicitudes/{solicitud_id}")
    assert r.status_code == 200, r.text
    return r.json()


def solicitar_y_pagar(como, ministracion_id, referencia="CH-0001"):
    """Dirección solicita el pago de una ministración y Finanzas lo registra con cheque."""
    from app.nucleo.tiempo import fecha_hoy
    r = como("direccion.restauracion").post(f"/api/pagos/ministraciones/{ministracion_id}/solicitar")
    assert r.status_code == 201, r.text
    solicitud_pago = r.json()
    r = como("finanzas").post(f"/api/pagos/solicitudes/{solicitud_pago['id']}/pagar", json={
        "fecha": fecha_hoy().isoformat(), "monto": solicitud_pago["monto"], "medio": "cheque",
        "referencia": referencia})
    assert r.status_code == 200, r.text
    return r.json()


def entregar_informe(como, pdf, solicitud_id, usuario="solicitante"):
    r = como(usuario).post(f"/api/solicitudes/{solicitud_id}/informe-final",
                           files=[("informe", ("informe.pdf", io.BytesIO(pdf), "application/pdf")),
                                  ("evidencias", ("evidencia.png", io.BytesIO(FOTO), "image/png"))])
    assert r.status_code == 201, r.text
    return r.json()


def visitar_en_campo(como, solicitud_id, porcentaje="100", observaciones="Cumple lo pactado."):
    """Etapa 1 de HU-21: el técnico de campo registra su visita."""
    return como("tecnico.campo").post(f"/api/cumplimiento/solicitudes/{solicitud_id}/visita", json={
        "porcentaje_cumplimiento": str(porcentaje), "observaciones": observaciones})


def verificar_en_campo(como, solicitud_id, porcentaje="100", observaciones="Cumple lo pactado."):
    """Etapa 2: la Delegación resuelve con la visita del técnico (la registra antes si todavía no existe)."""
    if como("delegacion.toluca").get(f"/api/cumplimiento/solicitudes/{solicitud_id}").json().get("visita") is None:
        r = visitar_en_campo(como, solicitud_id, porcentaje, observaciones)
        if r.status_code != 201:
            return r
    return como("delegacion.toluca").post(f"/api/cumplimiento/solicitudes/{solicitud_id}/verificacion", json={
        "porcentaje_cumplimiento": str(porcentaje), "observaciones": observaciones})


def hasta_verificada(como, pdf, programa="capturando_carbono", hectareas=5, usuario="solicitante"):
    """Contrato firmado → apoyo calculado → 1.ª ministración (si hay) → informe (CC) → verificación favorable.
    Devuelve `(publicacion_id, solicitud_id, ministraciones)`."""
    publicacion_id, solicitud_id, _ = hasta_contratada(como, pdf, programa, hectareas, usuario)
    apoyo = calcular_apoyo(como, solicitud_id)
    for ministracion in apoyo["ministraciones"]:
        if ministracion["condicion"] == "firma_contrato":
            solicitar_y_pagar(como, ministracion["id"], "CH-FIRMA")
    if programa == "capturando_carbono":
        entregar_informe(como, pdf, solicitud_id, usuario)
    r = verificar_en_campo(como, solicitud_id)
    assert r.status_code == 201, r.text
    return publicacion_id, solicitud_id, apoyo["ministraciones"]


def hasta_pagada(como, pdf, programa="capturando_carbono", hectareas=5, usuario="solicitante"):
    """Hasta pagar la última ministración (condición verificación). Devuelve `(publicacion_id, solicitud_id)`."""
    publicacion_id, solicitud_id, ministraciones = hasta_verificada(como, pdf, programa, hectareas, usuario)
    ultima = next(m for m in ministraciones if m["condicion"] == "verificacion")
    solicitar_y_pagar(como, ultima["id"], "CH-FINAL")
    return publicacion_id, solicitud_id
