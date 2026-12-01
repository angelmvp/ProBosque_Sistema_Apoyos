"""HU-09: programar visitas de campo, diagnóstico del predio y cierre de visita."""
from datetime import date

from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import DatosInvalidos, NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.seguimiento import visitas
from app.servicios.seguimiento.modelos import Visita
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud

router = APIRouter(prefix="/api/visitas", tags=["Visitas técnicas"])
VER, PROGRAMAR, DIAGNOSTICAR = "visitas.ver", "visitas.programar", "visitas.diagnosticar"


class ProgramarEntrada(BaseModel):
    solicitud_id: int
    fecha: date
    tecnico_id: int


class DiagnosticoEntrada(BaseModel):
    cobertura: str = ""
    accesibilidad: str = ""
    observaciones: str = Field(default="", max_length=2000)


class NoRealizadaEntrada(BaseModel):
    causa: str = Field(default="", max_length=1000)


def _salida(sesion: Session, visita: Visita) -> dict:
    solicitud = sesion.get(Solicitud, visita.solicitud_id)
    tecnico = sesion.get(Usuario, visita.tecnico_id)
    folio = solicitudes.folio_de(sesion, solicitud.id)
    return {
        "id": visita.id, "solicitud_id": solicitud.id, "folio": folio.valor if folio else None,
        "prefolio": solicitud.prefolio, "municipio": solicitud.municipio.nombre,
        "programa": solicitud.programa.nombre, "delegacion": solicitud.region.nombre,
        "predio": (solicitud.datos_501 or {}).get("predio_nombre", ""),
        "fecha_programada": visita.fecha_programada, "estado": visita.estado,
        "tecnico_id": tecnico.id, "tecnico": visitas._nombre(tecnico),
        "causa_no_realizada": visita.causa_no_realizada, "diagnostico": visita.diagnostico,
        "evidencias": [{"id": a, "url": f"/api/visitas/{visita.id}/evidencias/{a}"}
                       for a in visita.evidencias],
        "cerrada_en": visita.cerrada_en,
        "opciones": {"cobertura": visitas.COBERTURAS, "accesibilidad": visitas.ACCESIBILIDAD},
    }


@router.get("", summary="Visitas visibles para mi rol")
def listar(usuario: Usuario = Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return [_salida(sesion, v) for v in visitas.listar(sesion, usuario)]


@router.get("/programables", summary="Solicitudes con folio listas para programar visita")
def programables(_=Depends(requiere_permiso(PROGRAMAR)), sesion: Session = Depends(obtener_sesion)):
    return {
        "solicitudes": [{"solicitud_id": s.id, "folio": solicitudes.folio_de(sesion, s.id).valor,
                         "municipio": s.municipio.nombre, "programa": s.programa.nombre,
                         "predio": (s.datos_501 or {}).get("predio_nombre", "")}
                        for s in visitas.programables(sesion)],
        "tecnicos": [{"id": t.id, "nombre": visitas._nombre(t)} for t in visitas.tecnicos(sesion)],
    }


@router.post("", status_code=201, summary="Programa una visita y avisa a la persona solicitante")
def programar(entrada: ProgramarEntrada, usuario: Usuario = Depends(requiere_permiso(PROGRAMAR)),
              sesion: Session = Depends(obtener_sesion)):
    solicitud = sesion.get(Solicitud, entrada.solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    visita = visitas.programar(sesion, solicitud, entrada.fecha, entrada.tecnico_id, usuario)
    return _salida(sesion, visita)


@router.get("/{visita_id}")
def detalle(visita_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    visita = visitas.visita_o_404(sesion, visita_id)
    visitas.exigir_acceso(sesion, visita, usuario)
    return _salida(sesion, visita)


@router.put("/{visita_id}/diagnostico", summary="Guarda el diagnóstico (borrador)")
def diagnostico(visita_id: int, entrada: DiagnosticoEntrada,
                usuario: Usuario = Depends(requiere_permiso(DIAGNOSTICAR)),
                sesion: Session = Depends(obtener_sesion)):
    visita = visitas.visita_o_404(sesion, visita_id)
    visitas.exigir_acceso(sesion, visita, usuario)
    visitas.guardar_diagnostico(sesion, visita, usuario, entrada.model_dump())
    return _salida(sesion, visita)


@router.post("/{visita_id}/evidencias", summary="Adjunta evidencia fotográfica")
async def evidencia(visita_id: int, archivo: UploadFile = File(...),
                    usuario: Usuario = Depends(requiere_permiso(DIAGNOSTICAR)),
                    sesion: Session = Depends(obtener_sesion)):
    visita = visitas.visita_o_404(sesion, visita_id)
    visitas.exigir_acceso(sesion, visita, usuario)
    contenido = await archivo.read()
    if not contenido:
        raise DatosInvalidos("El archivo está vacío.")
    visitas.agregar_evidencia(sesion, visita, usuario, archivo.filename or "evidencia", contenido)
    return _salida(sesion, visita)


@router.get("/{visita_id}/evidencias/{archivo_id}")
def ver_evidencia(visita_id: int, archivo_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
                  sesion: Session = Depends(obtener_sesion)):
    visita = visitas.visita_o_404(sesion, visita_id)
    visitas.exigir_acceso(sesion, visita, usuario)
    if archivo_id not in visita.evidencias:
        raise NoEncontrado("La evidencia no existe.")
    archivo = sesion.get(Archivo, archivo_id)
    return FileResponse(ruta_de_archivo(archivo), media_type=archivo.tipo_mime,
                        headers={"Content-Disposition": f'inline; filename="{archivo.nombre_original}"'})


@router.post("/{visita_id}/cerrar", summary="Cierra la visita y liga el diagnóstico al expediente")
def cerrar(visita_id: int, usuario: Usuario = Depends(requiere_permiso(DIAGNOSTICAR)),
           sesion: Session = Depends(obtener_sesion)):
    visita = visitas.visita_o_404(sesion, visita_id)
    visitas.exigir_acceso(sesion, visita, usuario)
    visitas.cerrar(sesion, visita, usuario)
    return _salida(sesion, visita)


@router.post("/{visita_id}/no-realizada", summary="Registra que la visita no se realizó")
def no_realizada(visita_id: int, entrada: NoRealizadaEntrada,
                 usuario: Usuario = Depends(requiere_permiso(DIAGNOSTICAR)),
                 sesion: Session = Depends(obtener_sesion)):
    visita = visitas.visita_o_404(sesion, visita_id)
    visitas.exigir_acceso(sesion, visita, usuario)
    visitas.no_realizada(sesion, visita, usuario, entrada.causa)
    return _salida(sesion, visita)
