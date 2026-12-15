"""Estudio técnico por tercero de RHF: se sube el PDF y lo revisa el técnico (borrador sin mockup)."""
from datetime import date

from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.estudios import servicio

router = APIRouter(prefix="/api/estudios-tecnicos", tags=["Estudio técnico RHF"])
VER, SUBIR, REVISAR = "estudios.ver", "estudios.subir", "estudios.revisar"
VALIDAR = "estudios.validar"


class Revision(BaseModel):
    aprobado: bool
    observaciones: str = ""


@router.get("/solicitudes", summary="Solicitudes RHF donde se sube o revisa el estudio")
def solicitudes(usuario: Usuario = Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return {"solicitudes": servicio.propias_para_subir(sesion, usuario)}


@router.get("/solicitud/{solicitud_id}", summary="Estudios técnicos de una solicitud RHF")
def listar(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
           sesion: Session = Depends(obtener_sesion)):
    servicio.accesible(sesion, solicitud_id, usuario)
    return {"estudios": [servicio.a_dict(e) for e in servicio.de_solicitud(sesion, solicitud_id)]}


@router.post("/solicitud/{solicitud_id}", summary="Sube el PDF del estudio técnico")
async def subir(solicitud_id: int, responsable: str = Form(...), fecha_estudio: date = Form(...),
                resumen: str = Form(""), archivo: UploadFile = File(...),
                usuario: Usuario = Depends(requiere_permiso(SUBIR)), sesion: Session = Depends(obtener_sesion)):
    e = servicio.subir(sesion, solicitud_id, usuario, responsable=responsable, fecha_estudio=fecha_estudio,
                       resumen=resumen, nombre=archivo.filename or "estudio.pdf", contenido=await archivo.read())
    return servicio.a_dict(e)


@router.post("/{estudio_id}/validar", summary="Dirección valida el estudio y lo manda al técnico")
def validar(estudio_id: int, usuario: Usuario = Depends(requiere_permiso(VALIDAR)),
            sesion: Session = Depends(obtener_sesion)):
    return servicio.a_dict(servicio.validar_direccion(sesion, servicio.obtener(sesion, estudio_id), usuario))


@router.post("/{estudio_id}/revision", summary="El técnico aprueba o devuelve el estudio")
def revisar(estudio_id: int, entrada: Revision, usuario: Usuario = Depends(requiere_permiso(REVISAR)),
            sesion: Session = Depends(obtener_sesion)):
    e = servicio.revisar(sesion, servicio.obtener(sesion, estudio_id), usuario, aprobado=entrada.aprobado,
                         observaciones=entrada.observaciones)
    return servicio.a_dict(e)


@router.get("/{estudio_id}/archivo", summary="Ve el PDF del estudio")
def ver(estudio_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
        sesion: Session = Depends(obtener_sesion)):
    e = servicio.obtener(sesion, estudio_id)
    servicio.accesible(sesion, e.solicitud_id, usuario)
    a = sesion.get(Archivo, e.archivo_id)
    return FileResponse(ruta_de_archivo(a), media_type="application/pdf",
                        headers={"Content-Disposition": f'inline; filename="{a.nombre_original}"'})
