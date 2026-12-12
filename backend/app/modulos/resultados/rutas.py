"""HU-16: Dirección elige los listados y publica. Con acta emitida; una sola vez por convocatoria."""
from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.modulos.resultados.esquemas import PublicarEntrada
from app.nucleo.base_datos import obtener_sesion
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.resultados import servicio

router = APIRouter(prefix="/api/resultados", tags=["HU-16 Publicación de resultados"])
PUBLICAR = "resultados.publicar"


@router.get("/convocatorias", summary="Convocatorias con acta emitida, publicadas o por publicar")
def convocatorias(_usuario=Depends(requiere_permiso(PUBLICAR)), sesion: Session = Depends(obtener_sesion)):
    return {"convocatorias": servicio.convocatorias_para_publicar(sesion)}


@router.get("/convocatorias/{publicacion_id}", summary="Estado de la publicación de una convocatoria")
def detalle(publicacion_id: int, _usuario=Depends(requiere_permiso(PUBLICAR)),
            sesion: Session = Depends(obtener_sesion)):
    return servicio.estado_de_convocatoria(sesion, publicacion_id)


@router.post("/convocatorias/{publicacion_id}/vista-previa", summary="Vista previa de los listados elegidos")
def vista_previa(publicacion_id: int, entrada: PublicarEntrada, _usuario=Depends(requiere_permiso(PUBLICAR)),
                 sesion: Session = Depends(obtener_sesion)):
    return servicio.vista_previa(sesion, publicacion_id, entrada.listados)


@router.get("/convocatorias/{publicacion_id}/vista-previa/pdf",
            summary="PDF de los listados elegidos antes de publicar (no guarda nada)")
def vista_previa_pdf(publicacion_id: int, listados: list[str] | None = Query(None), descargar: bool = False,
                     _usuario=Depends(requiere_permiso(PUBLICAR)), sesion: Session = Depends(obtener_sesion)):
    disposicion = "attachment" if descargar else "inline"
    return Response(servicio.pdf_vista_previa(sesion, publicacion_id, listados), media_type="application/pdf",
                    headers={"Content-Disposition": f'{disposicion}; filename="resultados-{publicacion_id}-vista-previa.pdf"'})


@router.post("/convocatorias/{publicacion_id}/publicar", summary="Publica los listados elegidos (una sola vez)")
def publicar(publicacion_id: int, entrada: PublicarEntrada, usuario: Usuario = Depends(requiere_permiso(PUBLICAR)),
             sesion: Session = Depends(obtener_sesion)):
    servicio.publicar(sesion, publicacion_id, usuario, entrada.listados)
    return servicio.estado_de_convocatoria(sesion, publicacion_id)


@router.get("/convocatorias/{publicacion_id}/pdf", summary="PDF de los resultados publicados (Dirección)")
def pdf(publicacion_id: int, _usuario=Depends(requiere_permiso(PUBLICAR)), sesion: Session = Depends(obtener_sesion)):
    registro = sesion.get(Archivo, servicio.archivo_id(sesion, publicacion_id))
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'inline; filename="{registro.nombre_original}"'})
