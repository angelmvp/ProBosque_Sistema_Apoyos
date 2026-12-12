"""HU-16: consulta pública de resultados, sin sesión. Lee solo `resultados_items` (nombre ya censurado)."""
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.resultados import servicio

router = APIRouter(prefix="/api/publico/resultados", tags=["HU-16 Resultados públicos"])


@router.get("", summary="Convocatorias con resultados publicados")
def listar(sesion: Session = Depends(obtener_sesion)):
    return {"convocatorias": servicio.publicados(sesion)}


@router.get("/{publicacion_id}", summary="Listados publicados de una convocatoria")
def detalle(publicacion_id: int, sesion: Session = Depends(obtener_sesion)):
    return servicio.publicado(sesion, publicacion_id)


@router.get("/{publicacion_id}/pdf", summary="Descarga los resultados en PDF")
def pdf(publicacion_id: int, descargar: bool = False, sesion: Session = Depends(obtener_sesion)):
    registro = sesion.get(Archivo, servicio.archivo_id(sesion, publicacion_id))
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})
