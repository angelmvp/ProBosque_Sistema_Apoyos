"""HU-13 (puntaje) y HU-14 (priorización y lista de espera)."""
from decimal import Decimal

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import NoEncontrado
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.priorizacion import puntaje as puntajes, servicio
from app.servicios.solicitudes.modelos import Solicitud

router = APIRouter(prefix="/api/priorizacion", tags=["HU-13 y HU-14 Priorización"])
VER, GESTIONAR = "priorizacion.ver", "priorizacion.gestionar"


def _solicitud(sesion: Session, solicitud_id: int) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    return solicitud


@router.post("/solicitudes/{solicitud_id}/puntaje", summary="Calcula (o recalcula) el puntaje de una solicitud factible")
def calcular_puntaje(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(GESTIONAR)),
                     sesion: Session = Depends(obtener_sesion)):
    return puntajes.a_dict(puntajes.calcular(sesion, _solicitud(sesion, solicitud_id), usuario))


@router.get("/solicitudes/{solicitud_id}/puntaje", summary="Puntaje vigente con su desglose")
def ver_puntaje(solicitud_id: int, _usuario=Depends(requiere_permiso(VER)),
                sesion: Session = Depends(obtener_sesion)):
    _solicitud(sesion, solicitud_id)
    puntaje = puntajes.obtener(sesion, solicitud_id)
    if puntaje is None:
        raise NoEncontrado("La solicitud todavía no tiene puntaje.")
    return puntajes.a_dict(puntaje)


@router.get("/convocatorias", summary="Convocatorias con solicitudes factibles o propuesta")
def convocatorias(_usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return {"convocatorias": servicio.convocatorias(sesion)}


@router.get("/convocatorias/{publicacion_id}/puntajes", summary="Solicitudes factibles con su puntaje")
def puntajes_de_convocatoria(publicacion_id: int, _usuario=Depends(requiere_permiso(VER)),
                             sesion: Session = Depends(obtener_sesion)):
    publicacion = servicio.convocatoria(sesion, publicacion_id)
    return {"convocatoria": servicio.resumen_convocatoria(sesion, publicacion),
            "puntajes": servicio.puntajes_de_convocatoria(sesion, publicacion_id),
            "valores_de_referencia": True, "nota": puntajes.NOTA_REFERENCIA}


@router.post("/convocatorias/{publicacion_id}/puntajes", summary="Recalcula el puntaje de todas las factibles")
def recalcular_puntajes(publicacion_id: int, usuario: Usuario = Depends(requiere_permiso(GESTIONAR)),
                        sesion: Session = Depends(obtener_sesion)):
    publicacion = servicio.convocatoria(sesion, publicacion_id)
    return {"convocatoria": servicio.resumen_convocatoria(sesion, publicacion),
            "puntajes": servicio.calcular_todos(sesion, publicacion_id, usuario),
            "valores_de_referencia": True, "nota": puntajes.NOTA_REFERENCIA}


@router.post("/convocatorias/{publicacion_id}/propuesta", summary="Genera (o regenera) la propuesta")
def generar(publicacion_id: int, usuario: Usuario = Depends(requiere_permiso(GESTIONAR)),
            sesion: Session = Depends(obtener_sesion)):
    return servicio.a_dict(sesion, servicio.generar(sesion, publicacion_id, usuario))


@router.get("/convocatorias/{publicacion_id}/propuesta", summary="Propuesta vigente")
def propuesta(publicacion_id: int, _usuario=Depends(requiere_permiso(VER)),
              sesion: Session = Depends(obtener_sesion)):
    servicio.convocatoria(sesion, publicacion_id)
    priorizacion = servicio.obtener(sesion, publicacion_id)
    if priorizacion is None:
        raise NoEncontrado("La convocatoria todavía no tiene propuesta.")
    return servicio.a_dict(sesion, priorizacion)


class MontoCorte(BaseModel):
    monto_autorizado: Decimal


@router.put("/convocatorias/{publicacion_id}/propuesta/corte", summary="Cambia el monto del corte de la propuesta")
def cambiar_monto(publicacion_id: int, entrada: MontoCorte, usuario: Usuario = Depends(requiere_permiso(GESTIONAR)),
                  sesion: Session = Depends(obtener_sesion)):
    servicio.convocatoria(sesion, publicacion_id)
    return servicio.a_dict(sesion, servicio.cambiar_monto_de_la_propuesta(
        sesion, publicacion_id, entrada.monto_autorizado, usuario))


@router.post("/convocatorias/{publicacion_id}/propuesta/enviar", summary="Envía la propuesta al comité")
def enviar(publicacion_id: int, usuario: Usuario = Depends(requiere_permiso(GESTIONAR)),
           sesion: Session = Depends(obtener_sesion)):
    return servicio.a_dict(sesion, servicio.enviar_al_comite(sesion, publicacion_id, usuario))
