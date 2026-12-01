"""Ayudas para ligar productos del seguimiento (diagnóstico, dictamen) al expediente."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto
from app.servicios.expedientes.modelos import Expediente, ExpedienteDocumento
from app.servicios.solicitudes.modelos import Solicitud


def de_solicitud(sesion: Session, solicitud: Solicitud) -> Expediente:
    expediente = sesion.scalar(select(Expediente).where(Expediente.solicitud_id == solicitud.id))
    if expediente is None:
        raise Conflicto("La solicitud todavía no tiene expediente: primero debe tener folio.")
    return expediente


def agregar_documento(sesion: Session, expediente: Expediente, archivo_id: int, tipo: str,
                      etiqueta: str) -> None:
    if any(d.archivo_id == archivo_id for d in expediente.documentos):
        return
    expediente.documentos.append(ExpedienteDocumento(
        archivo_id=archivo_id, origen="generado", tipo=tipo, etiqueta=etiqueta))
    sesion.flush()
