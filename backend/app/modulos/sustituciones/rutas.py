"""HU-35: sustitución de una baja con la lista de espera (Dirección de programa)."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.modulos.sustituciones.esquemas import SustitucionEntrada
from app.nucleo.base_datos import obtener_sesion
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.sustituciones import servicio

router = APIRouter(prefix="/api/sustituciones", tags=["HU-35 Sustitución con la lista de espera"])
VER = "sustituciones.ver"
APLICAR = "sustituciones.aplicar"


@router.get("", summary="Bajas por sustituir y sustituciones aplicadas")
def bandeja(_usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return servicio.bandeja(sesion)


@router.get("/bajas/{baja_id}", summary="La baja, el recurso liberado y la lista de espera con su cabida")
def contexto(baja_id: int, _usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return servicio.contexto(sesion, baja_id)


@router.post("/bajas/{baja_id}", status_code=201, summary="Reasigna el recurso a una candidata de la lista de espera")
def aplicar(baja_id: int, entrada: SustitucionEntrada, usuario: Usuario = Depends(requiere_permiso(APLICAR)),
            sesion: Session = Depends(obtener_sesion)):
    servicio.aplicar(sesion, baja_id, usuario, entrada.candidata_id, entrada.motivo)
    return servicio.contexto(sesion, baja_id)
