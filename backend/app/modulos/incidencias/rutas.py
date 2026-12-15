"""HU-25: incumplimientos, suspensiones y bajas con evidencia (Unidad Jurídica)."""
from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.modulos.incidencias.esquemas import LevantamientoEntrada
from app.nucleo.base_datos import obtener_sesion
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.incidencias import servicio

router = APIRouter(prefix="/api/incidencias", tags=["HU-25 Incumplimientos, suspensiones y bajas"])
VER = "incidencias.ver"
REGISTRAR = "incidencias.registrar"


@router.get("", summary="Casos por atender (primero los posibles incumplimientos) e incidencias registradas")
def bandeja(programa: str | None = None, _usuario=Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    return servicio.bandeja(sesion, programa)


@router.get("/solicitudes/{solicitud_id}", summary="Caso de una solicitud y su historial de incidencias")
def detalle(solicitud_id: int, _usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return servicio.detalle(sesion, solicitud_id)


@router.post("/solicitudes/{solicitud_id}", status_code=201,
             summary="Registra la incidencia con evidencia: suspensión o baja")
def registrar(solicitud_id: int, causa: str = Form(""), fecha_deteccion: date | None = Form(None),
              descripcion: str = Form(""), accion: str = Form(""), evidencias: list[UploadFile] = File(default=[]),
              usuario: Usuario = Depends(requiere_permiso(REGISTRAR)), sesion: Session = Depends(obtener_sesion)):
    servicio.registrar_incidencia(
        sesion, solicitud_id, usuario,
        {"causa": causa, "fecha_deteccion": fecha_deteccion, "descripcion": descripcion, "accion": accion},
        [(e.filename or "evidencia", e.file.read()) for e in evidencias])
    return servicio.detalle(sesion, solicitud_id)


@router.post("/{incidencia_id}/levantar", summary="Levanta una suspensión con motivo")
def levantar(incidencia_id: int, entrada: LevantamientoEntrada,
             usuario: Usuario = Depends(requiere_permiso(REGISTRAR)), sesion: Session = Depends(obtener_sesion)):
    incidencia = servicio.levantar(sesion, incidencia_id, usuario, entrada.motivo)
    return servicio.detalle(sesion, incidencia.solicitud_id)
