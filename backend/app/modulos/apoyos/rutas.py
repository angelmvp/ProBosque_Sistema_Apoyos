"""HU-22: cálculo del apoyo y calendario de ministraciones (Finanzas)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.servicios.apoyos import ministraciones
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario

router = APIRouter(prefix="/api/apoyos", tags=["HU-22 Apoyos y ministraciones"])
CALCULAR = "apoyos.calcular"
VER = "apoyos.ver"


@router.get("/pendientes", summary="Solicitudes contratadas sin cálculo de apoyo")
def pendientes(_usuario=Depends(requiere_permiso(CALCULAR)), sesion: Session = Depends(obtener_sesion)):
    return {"solicitudes": ministraciones.pendientes(sesion)}


@router.post("/solicitudes/{solicitud_id}", summary="Calcula el apoyo y su calendario de ministraciones")
def calcular(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(CALCULAR)),
             sesion: Session = Depends(obtener_sesion)):
    ministraciones.calcular(sesion, solicitud_id, usuario)
    return ministraciones.a_dict(sesion, solicitud_id)


@router.get("/solicitudes/{solicitud_id}/vista-previa", summary="Desglose y ministraciones sin guardar")
def vista_previa(solicitud_id: int, _usuario=Depends(requiere_permiso(CALCULAR)),
                 sesion: Session = Depends(obtener_sesion)):
    return ministraciones.vista_previa(sesion, solicitud_id)


@router.get("/solicitudes/{solicitud_id}", summary="Cálculo y ministraciones de una solicitud")
def consultar(solicitud_id: int, _usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return ministraciones.a_dict(sesion, solicitud_id)
