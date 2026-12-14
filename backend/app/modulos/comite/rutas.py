"""HU-15: comité (Secretaría Técnica = Dirección General) con acuerdos, asistencia, votos y acta."""
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.modulos.comite.esquemas import AcuerdosEntrada, CorteEntrada, VotosEntrada
from app.nucleo.base_datos import obtener_sesion
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.comite import servicio

router = APIRouter(prefix="/api/comite", tags=["HU-15 Comité"])
APROBAR = "comite.aprobar"


@router.get("/convocatorias", summary="Convocatorias cuya propuesta ya llegó al comité")
def convocatorias(_usuario=Depends(requiere_permiso(APROBAR)), sesion: Session = Depends(obtener_sesion)):
    return {"convocatorias": servicio.convocatorias(sesion)}


@router.get("/convocatorias/{publicacion_id}", summary="Propuesta, acuerdos, integrantes y votos")
def detalle(publicacion_id: int, _usuario=Depends(requiere_permiso(APROBAR)),
            sesion: Session = Depends(obtener_sesion)):
    return servicio.contexto(sesion, publicacion_id)


@router.put("/convocatorias/{publicacion_id}/acuerdos", summary="Registra los acuerdos y la fecha de la sesión")
def acuerdos(publicacion_id: int, entrada: AcuerdosEntrada, usuario: Usuario = Depends(requiere_permiso(APROBAR)),
             sesion: Session = Depends(obtener_sesion)):
    servicio.guardar_acuerdos(sesion, publicacion_id, usuario, entrada.model_dump(exclude_unset=True))
    return servicio.contexto(sesion, publicacion_id)


@router.put("/convocatorias/{publicacion_id}/corte",
            summary="Monto autorizado para el corte: recalcula qué solicitudes caben (puede superar el presupuesto)")
def corte(publicacion_id: int, entrada: CorteEntrada, usuario: Usuario = Depends(requiere_permiso(APROBAR)),
          sesion: Session = Depends(obtener_sesion)):
    servicio.actualizar_corte(sesion, publicacion_id, usuario, entrada.monto_autorizado)
    return servicio.contexto(sesion, publicacion_id)


@router.put("/convocatorias/{publicacion_id}/votos", summary="Registra asistencia y voto de cada integrante")
def votos(publicacion_id: int, entrada: VotosEntrada, usuario: Usuario = Depends(requiere_permiso(APROBAR)),
          sesion: Session = Depends(obtener_sesion)):
    servicio.guardar_votos(sesion, publicacion_id, usuario, [v.model_dump() for v in entrada.votos])
    return servicio.contexto(sesion, publicacion_id)


@router.post("/convocatorias/{publicacion_id}/acta/emitir", summary="Emite el acta (inmutable)")
def emitir(publicacion_id: int, usuario: Usuario = Depends(requiere_permiso(APROBAR)),
           sesion: Session = Depends(obtener_sesion)):
    servicio.emitir_acta(sesion, publicacion_id, usuario)
    return servicio.contexto(sesion, publicacion_id)


@router.get("/convocatorias/{publicacion_id}/acta/archivo", summary="PDF del acta emitida")
def archivo(publicacion_id: int, descargar: bool = False, _usuario=Depends(requiere_permiso(APROBAR)),
            sesion: Session = Depends(obtener_sesion)):
    registro = sesion.get(Archivo, servicio.archivo_id(sesion, publicacion_id))
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})
