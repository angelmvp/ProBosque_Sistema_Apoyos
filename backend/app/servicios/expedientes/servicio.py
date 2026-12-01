"""Consulta de expedientes con alcance por rol (HU-01-CA-1)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import NoEncontrado
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.autenticacion.servicio import exigir_permiso, permisos_de
from app.servicios.expedientes.modelos import Expediente

VER_TODOS = "expedientes.ver_todos"
VER_DELEGACION = "expedientes.ver_delegacion"


def listar_visibles(sesion: Session, usuario: Usuario) -> list[Expediente]:
    """Dirección ve todos; una delegación solo los de su región; el resto recibe 403."""
    permisos = permisos_de(usuario)
    consulta = select(Expediente).order_by(Expediente.id)
    if VER_TODOS in permisos:
        return list(sesion.scalars(consulta))
    exigir_permiso(sesion, usuario, VER_DELEGACION, recurso="/api/expedientes")
    if usuario.region_id is None:
        return []
    return list(sesion.scalars(consulta.where(Expediente.region_id == usuario.region_id)))


def obtener_visible(sesion: Session, usuario: Usuario, expediente_id: int) -> Expediente:
    """Dirección (ver_todos) ve cualquiera; una delegación, solo los de su región. Fuera de alcance
    responde como si no existiera, para no revelar expedientes de otra delegación."""
    visibles = listar_visibles(sesion, usuario)
    expediente = next((e for e in visibles if e.id == expediente_id), None)
    if expediente is None:
        raise NoEncontrado("El expediente no existe.")
    return expediente
