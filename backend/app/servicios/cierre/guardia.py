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


MENSAJE_CERRADA_PARA_SOLICITAR = (
    "La convocatoria ya cerró: ya no puedes aplicar ni enviar solicitudes. "
    "Puedes consultar tus solicitudes ya enviadas, incluido el número de refrendo que guardaste en ellas.")


def convocatoria_cerrada(sesion: Session, publicacion_id: int | None) -> bool:
    """¿La convocatoria ya tiene su cierre del ejercicio (HU-26)?"""
    return bool(publicacion_id) and sesion.scalar(select(CierreConvocatoria.id).where(
        CierreConvocatoria.publicacion_id == publicacion_id)) is not None


def exigir_abierta_para_solicitar(sesion: Session, publicacion_id: int | None) -> None:
    """Después del cierre nadie inicia ni envía una solicitud nueva a esa convocatoria (409 con aviso claro)."""
    if convocatoria_cerrada(sesion, publicacion_id):
        raise Conflicto(MENSAJE_CERRADA_PARA_SOLICITAR)
