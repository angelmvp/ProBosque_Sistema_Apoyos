"""Dictámenes. HU-11: dictamen técnico de elegibilidad."""
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.seguimiento import dictamenes
from app.servicios.seguimiento.modelos import DictamenTecnico
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud

router = APIRouter(prefix="/api/dictamenes", tags=["Dictámenes"])
VER, EMITIR = "dictamenes.ver", "dictamenes.emitir"


class CriteriosEntrada(BaseModel):
    zona_elegible: bool = False
    vegetacion_acorde: bool = False
    recibe_otro_pago_ambiental: bool = False
    zona_prioritaria: bool = False
    sin_sobreposicion: bool = False
    primera_vez: bool = False
    observaciones_viabilidad: str = Field(default="", max_length=3000)
    cuenca: str = Field(default="", max_length=20)  # solo SAH
    sah: dict[str, str] = Field(default_factory=dict)  # solo SAH: criterio -> opción


class DictamenEntrada(BaseModel):
    criterios: CriteriosEntrada = CriteriosEntrada()
    resultado: str = ""
    fundamento: str = Field(default="", max_length=3000)
    observaciones: str = Field(default="", max_length=3000)


def _solicitud(sesion: Session, solicitud_id: int) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    return solicitud


def _detalle(sesion: Session, solicitud: Solicitud) -> dict:
    folio = solicitudes.folio_de(sesion, solicitud.id)
    return {"solicitud_id": solicitud.id, "folio": folio.valor if folio else None,
            "programa": solicitud.programa.nombre, "municipio": solicitud.municipio.nombre,
            "estado_solicitud": solicitud.estado,
            "contexto": dictamenes.contexto(sesion, solicitud),
            "dictamen": dictamenes.a_dict(dictamenes.obtener(sesion, solicitud.id))}


@router.get("", summary="Bandeja de dictámenes técnicos")
def bandeja(_usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    filas = []
    for solicitud in dictamenes.elegibles_para_dictamen(sesion):
        ctx = dictamenes.contexto(sesion, solicitud)
        dictamen = dictamenes.obtener(sesion, solicitud.id)
        folio = solicitudes.folio_de(sesion, solicitud.id)
        filas.append({"solicitud_id": solicitud.id, "folio": folio.valor if folio else None,
                      "programa": solicitud.programa.nombre, "municipio": solicitud.municipio.nombre,
                      "expediente_completo": ctx["expediente_completo"], "pendientes": ctx["pendientes"],
                      "estado": dictamen.estado if dictamen else "sin_dictamen",
                      "resultado": dictamen.resultado if dictamen else ""})
    return {"dictamenes": filas}


@router.get("/solicitudes/{solicitud_id}")
def detalle(solicitud_id: int, _usuario=Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    return _detalle(sesion, _solicitud(sesion, solicitud_id))


@router.put("/solicitudes/{solicitud_id}/borrador", summary="Guarda el dictamen sin emitirlo")
def borrador(solicitud_id: int, entrada: DictamenEntrada,
             usuario: Usuario = Depends(requiere_permiso(EMITIR)),
             sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id)
    dictamenes.guardar_borrador(sesion, solicitud, usuario, entrada.model_dump())
    return _detalle(sesion, solicitud)


@router.post("/solicitudes/{solicitud_id}/emitir", summary="Emite el dictamen técnico")
def emitir(solicitud_id: int, entrada: DictamenEntrada,
           usuario: Usuario = Depends(requiere_permiso(EMITIR)),
           sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id)
    dictamenes.emitir(sesion, solicitud, usuario, entrada.model_dump())
    return _detalle(sesion, solicitud)


@router.get("/solicitudes/{solicitud_id}/archivo")
def archivo(solicitud_id: int, descargar: bool = False, _usuario=Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    dictamen = dictamenes.obtener(sesion, solicitud_id)
    if dictamen is None or not dictamen.archivo_id:
        raise NoEncontrado("El dictamen todavía no fue emitido.")
    registro = sesion.get(Archivo, dictamen.archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})
