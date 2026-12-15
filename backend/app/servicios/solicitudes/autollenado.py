"""Autollenado con datos ficticios para PRUEBAS (HABILITAR_AUTOLLENADO=true).

No se salta nada: devuelve datos para el formulario y adjunta documentos de ejemplo por el mismo
camino que una carga normal; después el formulario sigue pasando por las mismas validaciones.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import DatosInvalidos
from app.servicios import programas
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.catalogo import servicio as catalogo
from app.servicios.requisitos.modelos import ConceptoSuperficie
from app.servicios.solicitudes import servicio
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

# Demás personas de la solicitud: los mismos nombres que traen las actas de prueba.
PERSONAS = {
    "secretario": ("Persona", "Secretaria", "de Prueba"),
    "tesorero": ("Persona", "Tesorera", "de Prueba"),
    "segunda_beneficiaria": ("Ana Patricia", "Sánchez", "Cruz"),
}
DENOMINACIONES = {"nucleo_agrario": "Ejido La Muestra", "sociedad": "Plantaciones de Muestra, S.P.R. de R.L."}

# No hay registro de solicitantes (ver docs/decisiones.md): la identidad de la cuenta de prueba
# va aquí y coincide con ine-prueba.pdf. Las demás cuentas usan los datos genéricos.
IDENTIDAD_GENERICA = {"fecha_nacimiento": "1984-03-15", "sexo": "H", "curp": "PEGJ840315HMCRRN08",
                      "tipo_identificacion": "INE", "folio_identificacion": "PRGRJN84031515H400"}
IDENTIDADES = {
    "solicitante@probosque.test": {
        "fecha_nacimiento": "1985-02-14", "sexo": "M", "curp": "SOPS850214MMCLRF03",
        "tipo_identificacion": "INE", "folio_identificacion": "SLPRSF85021415M100"},
}


def _titular(solicitud: Solicitud) -> tuple[str, str, str]:
    """Nombre de la persona solicitante, tomado de su cuenta."""
    cuenta = solicitud.solicitante
    return cuenta.nombre, cuenta.apellido_paterno or "", cuenta.apellido_materno or ""


def datos_501(sesion: Session, solicitud: Solicitud, tipo_persona: str = "propietario") -> dict:
    if tipo_persona not in servicio.PERSONAS_POR_TIPO:
        raise DatosInvalidos("El tipo de persona no es válido.")
    concepto = sesion.scalar(select(ConceptoSuperficie).where(
        ConceptoSuperficie.programa_clave == solicitud.programa.clave
    ).order_by(ConceptoSuperficie.orden))
    cp = _cp_de(sesion, solicitud)
    # SAH pide al menos 20 ha; en MFS la superficie debe caber en la modalidad (la 5: más de 7 y hasta 95 ha).
    superficie = "25" if solicitud.programa.clave in programas.NUEVOS else "5"
    personas = {
        clave: {"nombre": n, "primer_apellido": a, "segundo_apellido": b}
        for clave, (n, a, b) in {"solicitante": _titular(solicitud), **PERSONAS}.items()
        if clave in servicio.PERSONAS_POR_TIPO[tipo_persona]
    }
    return {
        "tipo_persona": tipo_persona,
        "tipo_persona_otro": "Asociación de productores" if tipo_persona == "otro" else "",
        "denominacion": DENOMINACIONES.get(tipo_persona, ""),
        "refrendo": {"aplica": "no", "folios": []},
        "personas": personas,
        "grupos": ["Ninguno"],
        "predio_nombre": "Predio La Sierra (prueba)",
        "predio_codigo_postal": cp.codigo_postal if cp else "",
        "poblacion_localidad": cp.asentamiento if cp else "San Miguel de Prueba",
        "pmf_vigente": "si", "cuenta_certificado": "si", "tipo_certificado": "Certificado de plantación",
        "superficie_total": superficie,
        "superficies": {concepto.clave: superficie} if concepto else {},
        **({"mfs_modalidad": "5"} if solicitud.programa.clave == programas.MFS else {}),
        "otro_programa_beneficiado": "no", "otro_programa_detalle": "",
        "mantenimiento_navidena_anio": "",
        "declaratoria_no_litigio": True,
    }


def datos_502(solicitud: Solicitud, sesion: Session | None = None) -> dict:
    cp = _cp_de(sesion, solicitud)
    nombres, primero, segundo = _titular(solicitud)
    return {
        "primer_apellido": primero, "segundo_apellido": segundo, "nombres": nombres,
        **IDENTIDADES.get(solicitud.solicitante.correo, IDENTIDAD_GENERICA),
        "estado_civil": "Casado(a)", "grado_estudios": "Bachillerato", "nacionalidad": "México",
        "entidad_nacimiento": "Estado de México",
        "telefono_fijo": "", "telefono_celular": "7221234567",
        "correo_electronico": solicitud.solicitante.correo, "cuenta_red_social": "",
        "calle": "Camino a la Sierra", "numero_exterior": "12", "numero_interior": "",
        "colonia": cp.asentamiento if cp else "Centro", "entre_calle": "", "y_calle": "", "otra_referencia": "",
        "localidad": cp.asentamiento if cp else "San Miguel de Prueba", "municipio": solicitud.municipio.nombre,
        "entidad": servicio.ENTIDAD_PREDETERMINADA, "codigo_postal": cp.codigo_postal if cp else "52140",
    }


def _cp_de(sesion: Session | None, solicitud: Solicitud):
    """Un código postal real del municipio de la solicitud, para que el autollenado pase las validaciones."""
    if sesion is None:
        return None
    return catalogo.primer_codigo_postal(sesion, servicio.ENTIDAD_PREDETERMINADA, solicitud.municipio.nombre)


def adjuntar_documentos(sesion: Session, solicitud: Solicitud, usuario: Usuario, paso: int) -> int:
    """Adjunta un PDF de ejemplo en cada documento obligatorio que aplica en el paso 3 o 4."""
    if paso not in {3, 4}:
        raise DatosInvalidos("El autollenado de documentos solo aplica en los pasos 3 y 4.")
    grupos = {"identidad_representacion"} if paso == 3 else {"propiedad_modalidad", "programa"}
    adjuntados = 0
    for item in servicio.documentos_a_revisar(sesion, solicitud):
        if item["grupo"] in grupos and item["obligatorio"] and not item["entregado"]:
            contenido = construir_pdf([f"DOCUMENTO DE PRUEBA - {item['nombre']}",
                                       f"Solicitud {solicitud.prefolio}",
                                       "Generado con el autollenado de pruebas."],
                                      [(" ".join(_titular(solicitud)), "Persona solicitante")])
            servicio.agregar_documento(sesion, solicitud, item["clave"],
                                       f"{item['clave']}-prueba.pdf", contenido, usuario)
            adjuntados += 1
    return adjuntados
