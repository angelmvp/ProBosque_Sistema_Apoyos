"""Ayudas compartidas por las pruebas de solicitudes, recepción y expedientes."""
import io
from datetime import date, timedelta


def publicar_si_falta(como, programa="capturando_carbono", pdf: bytes | None = None,
                      priorizacion: dict | None = None):
    """Garantiza una convocatoria vigente del programa (solo se puede solicitar con una vigente).
    `priorizacion` agrega `presupuesto_total`, `cupos_maximos` y `tarifa_por_ha` al crearla."""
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


def datos_501(tipo_persona="propietario", superficies=None):
    return {
        "tipo_persona": tipo_persona,
        "denominacion": "Comunidad de prueba" if tipo_persona in ("nucleo_agrario", "sociedad") else "",
        "personas": {"solicitante": {"nombre": "Sofía", "primer_apellido": "Prueba"}},
        "grupos": ["Ninguno"],
        "predio_nombre": "Predio de prueba",
        "poblacion_localidad": "Localidad de prueba",
        "superficie_total": "5",
        "superficies": superficies if superficies is not None else {"cc_reforestacion": "5"},
        "declaratoria_no_litigio": True,
    }


def datos_502(municipio="Toluca"):
    return {
        "primer_apellido": "Prueba", "segundo_apellido": "Ejemplo", "nombres": "Sofía",
        "fecha_nacimiento": "1980-01-02", "sexo": "M", "estado_civil": "Soltera",
        "grado_estudios": "Licenciatura", "tipo_identificacion": "INE",
        "folio_identificacion": "123456789", "nacionalidad": "Mexicana",
        "entidad_nacimiento": "Estado de México", "curp": "AAAA000000HDFBBB01",
        "telefono_celular": "5512345678", "correo_electronico": "solicitante@probosque.test",
        "calle": "Calle de prueba", "numero_exterior": "10", "colonia": "Centro",
        "localidad": "Toluca", "municipio": municipio, "entidad": "Estado de México",
        "codigo_postal": "52140",
    }


def completar(cliente, solicitud_id, pdf, municipio="Toluca"):
    respuesta = cliente.put(f"/api/solicitudes/{solicitud_id}", json={
        "datos_501": datos_501(), "datos_502": datos_502(municipio), "aviso_privacidad": True,
    })
    assert respuesta.status_code == 200, respuesta.text
    for requisito in ("identificacion", "curp", "propiedad", "registro_plantacion"):
        respuesta = cliente.post(f"/api/solicitudes/{solicitud_id}/documentos",
                                 data={"requisito": requisito},
                                 files={"archivo": ("documento.pdf", io.BytesIO(pdf), "application/pdf")})
        assert respuesta.status_code == 200, respuesta.text
    assert cliente.post(f"/api/solicitudes/{solicitud_id}/pasos/2/validar").status_code == 200


def enviar(cliente, solicitud_id, pdf):
    completar(cliente, solicitud_id, pdf)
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
