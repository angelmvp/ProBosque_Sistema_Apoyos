"""Ayudas comunes de las etapas posteriores a la aprobación (contratos, apoyos, pagos y cierre)."""
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import AccesoDenegado, NoEncontrado
from app.servicios.autenticacion.modelos import Rol, Usuario
from app.servicios.seguimiento import correo
from app.servicios.solicitudes import folios
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.servicio import _nombre_completo_502


def dinero(valor) -> str | None:
    """Importes como texto con dos decimales (nunca float)."""
    return None if valor is None else str(Decimal(valor).quantize(Decimal("0.01")))


def nombre_de(solicitud: Solicitud) -> str:
    return _nombre_completo_502(solicitud.datos_502 or {}, solicitud.datos_501 or {})


def folio_de(sesion: Session, solicitud_id: int) -> str | None:
    folio = folios.folio_de(sesion, solicitud_id)
    return folio.valor if folio else None


def obtener_solicitud(sesion: Session, solicitud_id: int) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    return solicitud


def exigir_region(usuario: Usuario, solicitud: Solicitud) -> None:
    """La Delegación solo atiende solicitudes de su región (HU-01)."""
    if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
        raise AccesoDenegado("La solicitud pertenece a otra delegación.")


def sumar_meses(inicio: date, meses: int) -> date:
    mes = inicio.month - 1 + meses
    anio, mes = inicio.year + mes // 12, mes % 12 + 1
    ultimo = (date(anio + (mes == 12), mes % 12 + 1, 1) - date(anio, mes, 1)).days
    return date(anio, mes, min(inicio.day, ultimo))


def notificar_rol(sesion: Session, clave_rol: str, *, asunto: str, cuerpo: str, tipo: str,
                  solicitud_id: int | None = None) -> None:
    """Avisa a todas las personas con ese rol (bandeja de salida de HU-08)."""
    for usuario in sesion.scalars(select(Usuario).join(Rol, Usuario.rol_id == Rol.id).where(Rol.clave == clave_rol)):
        correo.enviar(sesion, destinatario=usuario.correo, tipo=tipo, asunto=asunto, cuerpo=cuerpo,
                      solicitud_id=solicitud_id)
