"""Una convocatoria cerrada (HU-26) no admite más operaciones. Lo consultan los demás servicios."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto
from app.servicios.cierre.modelos import CierreConvocatoria
from app.servicios.solicitudes.modelos import Solicitud


def exigir_abierta(sesion: Session, solicitud: Solicitud) -> None:
    if solicitud.publicacion_id and sesion.scalar(select(CierreConvocatoria.id).where(
            CierreConvocatoria.publicacion_id == solicitud.publicacion_id)) is not None:
        raise Conflicto("La convocatoria de esta solicitud ya está cerrada y no admite más operaciones.")
