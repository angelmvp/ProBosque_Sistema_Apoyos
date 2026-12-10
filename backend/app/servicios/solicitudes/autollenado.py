"""Autollenado con datos ficticios para PRUEBAS (HABILITAR_AUTOLLENADO=true).

No se salta nada: devuelve datos para el formulario y adjunta documentos de ejemplo por el mismo
camino que una carga normal; después el formulario sigue pasando por las mismas validaciones.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import DatosInvalidos
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.catalogo import servicio as catalogo
from app.servicios.requisitos.modelos import ConceptoSuperficie
from app.servicios.solicitudes import servicio
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

PERSONAS = {
    "solicitante": ("Juan Carlos", "Pérez", "García"),
    "secretario": ("María Elena", "López", "Hernández"),
    "tesorero": ("José Luis", "Martínez", "Ramírez"),
    "segunda_beneficiaria": ("Ana Patricia", "Sánchez", "Cruz"),
}


def datos_501(sesion: Session, solicitud: Solicitud, tipo_persona: str = "propietario") -> dict:
    if tipo_persona not in servicio.PERSONAS_POR_TIPO:
        raise DatosInvalidos("El tipo de persona no es válido.")
    concepto = sesion.scalar(select(ConceptoSuperficie).where(
        ConceptoSuperficie.programa_clave == solicitud.programa.clave
    ).order_by(ConceptoSuperficie.orden))
    cp = _cp_de(sesion, solicitud)
    personas = {
        clave: {"nombre": n, "primer_apellido": a, "segundo_apellido": b}
        for clave, (n, a, b) in PERSONAS.items() if clave in servicio.PERSONAS_POR_TIPO[tipo_persona]
    }
    return {
        "tipo_persona": tipo_persona,
        "tipo_persona_otro": "Asociación de productores" if tipo_persona == "otro" else "",
        "denominacion": ("Ejido San Miguel de Prueba" if tipo_persona == "nucleo_agrario"
                         else "Forestal de Prueba S.P.R. de R.L." if tipo_persona == "sociedad" else ""),
        "refrendo": {"aplica": "no", "folios": []},
        "personas": personas,
        "grupos": ["Ninguno"],
        "predio_nombre": "Predio La Sierra (prueba)",
        "predio_codigo_postal": cp.codigo_postal if cp else "",
        "poblacion_localidad": cp.asentamiento if cp else "San Miguel de Prueba",
        "pmf_vigente": "si", "cuenta_certificado": "si", "tipo_certificado": "Certificado de plantación",
        "superficie_total": "5",
        "superficies": {concepto.clave: "5"} if concepto else {},
        "otro_programa_beneficiado": "no", "otro_programa_detalle": "",
        "mantenimiento_navidena_anio": "",
        "declaratoria_no_litigio": True,
    }


def datos_502(solicitud: Solicitud, sesion: Session | None = None) -> dict:
    cp = _cp_de(sesion, solicitud)
    return {
        "primer_apellido": "Pérez", "segundo_apellido": "García", "nombres": "Juan Carlos",
        "fecha_nacimiento": "1984-03-15", "sexo": "H", "estado_civil": "Casado(a)",
        "grado_estudios": "Bachillerato", "tipo_identificacion": "INE",
        "folio_identificacion": "PRGRJN84031515H400", "nacionalidad": "México",
        "entidad_nacimiento": "Estado de México", "curp": "PEGJ840315HMCRRN08",
        "telefono_fijo": "", "telefono_celular": "7221234567",
        "correo_electronico": "prueba@probosque.test", "cuenta_red_social": "",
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
                                       "Generado con el autollenado de pruebas."])
            servicio.agregar_documento(sesion, solicitud, item["clave"],
                                       f"{item['clave']}-prueba.pdf", contenido, usuario)
            adjuntados += 1
    return adjuntados
