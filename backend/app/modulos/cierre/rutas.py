"""HU-26: cierre del ejercicio de la convocatoria (Dirección General)."""
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.cierre import padron as padrones, servicio

router = APIRouter(prefix="/api/cierre", tags=["HU-26 Cierre del ejercicio"])
CERRAR = "cierre.ejecutar"


@router.get("/padron", summary="HU-30: padrón de personas beneficiarias de todos los ejercicios")
def padron_general(q: str = "", programa: str = "",
                   _usuario=Depends(requiere_permiso(CERRAR)), sesion: Session = Depends(obtener_sesion)):
    return {"beneficiarias": padrones.listado(sesion, q, programa)}


@router.get("/padron/{solicitud_id}/historial", summary="HU-30: historial de una persona beneficiaria")
def padron_historial(solicitud_id: int, _usuario=Depends(requiere_permiso(CERRAR)),
                     sesion: Session = Depends(obtener_sesion)):
    historial = padrones.historial(sesion, solicitud_id)
    if historial is None:
        raise NoEncontrado("Esa solicitud no está en el padrón de personas beneficiarias.")
    return historial


@router.get("/convocatorias", summary="Convocatorias con acta emitida y su situación de cierre")
def convocatorias(_usuario=Depends(requiere_permiso(CERRAR)), sesion: Session = Depends(obtener_sesion)):
    return {"convocatorias": servicio.convocatorias(sesion)}


@router.get("/convocatorias/{publicacion_id}", summary="Resumen y bloqueos del cierre")
def detalle(publicacion_id: int, _usuario=Depends(requiere_permiso(CERRAR)), sesion: Session = Depends(obtener_sesion)):
    return servicio.contexto(sesion, publicacion_id)


@router.post("/convocatorias/{publicacion_id}/cerrar", summary="Cierra el ejercicio de la convocatoria")
def cerrar(publicacion_id: int, usuario: Usuario = Depends(requiere_permiso(CERRAR)),
           sesion: Session = Depends(obtener_sesion)):
    servicio.cerrar(sesion, publicacion_id, usuario)
    return servicio.contexto(sesion, publicacion_id)


@router.get("/convocatorias/{publicacion_id}/padron", summary="Padrón de personas beneficiarias en PDF")
def padron(publicacion_id: int, descargar: bool = False, usuario=Depends(requiere_permiso(CERRAR)),
           sesion: Session = Depends(obtener_sesion)):
    contenido = padrones.construir(sesion, servicio.convocatoria(sesion, publicacion_id), usuario)
    disposicion = "attachment" if descargar else "inline"
    return Response(contenido, media_type="application/pdf",
                    headers={"Content-Disposition": f'{disposicion}; filename="padron-{publicacion_id}.pdf"'})


@router.get("/convocatorias/{publicacion_id}/archivo", summary="PDF de resultados del cierre")
def archivo(publicacion_id: int, descargar: bool = False, _usuario=Depends(requiere_permiso(CERRAR)),
            sesion: Session = Depends(obtener_sesion)):
    registro = sesion.get(Archivo, servicio.archivo_id(sesion, publicacion_id))
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})
