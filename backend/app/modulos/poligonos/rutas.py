"""HU-10: polígono georreferenciado del predio. HU-10.5: validación de la Delegación Regional."""
from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import AccesoDenegado, DatosInvalidos, NoEncontrado
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.seguimiento import dictamenes, poligonos
from app.servicios.seguimiento import zona as zonas
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud

router = APIRouter(prefix="/api/poligonos", tags=["Polígonos"])
CAPTURAR, VER, VALIDAR = "poligonos.capturar", "poligonos.ver", "poligonos.validar"


class Vertice(BaseModel):
    lat: float
    lon: float


class PoligonoEntrada(BaseModel):
    vertices: list[Vertice]


class ValidacionEntrada(BaseModel):
    decision: str  # validar | devolver
    zona_correcta: bool = False
    trazo_correcto: bool = False
    observaciones: str = Field(default="", max_length=3000)


def _nombre(sesion: Session, usuario_id: int | None) -> str:
    usuario = sesion.get(Usuario, usuario_id) if usuario_id else None
    if usuario is None:
        return ""
    return " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))


def _poligono_dict(sesion: Session, poligono) -> dict:
    datos = poligonos.a_dict(poligono)
    datos["capturado_por"] = _nombre(sesion, poligono.capturado_por_id)
    datos["validacion"]["validado_por"] = _nombre(sesion, poligono.validado_por_id)
    return datos


def _solicitud(sesion: Session, solicitud_id: int, usuario: Usuario) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
        raise AccesoDenegado("La solicitud no pertenece a tu delegación.")
    return solicitud


@router.get("/pendientes", summary="Solicitudes con folio para capturar polígono")
def pendientes(usuario: Usuario = Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    filas = []
    for solicitud in dictamenes.elegibles_para_dictamen(sesion):
        if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
            continue
        poligono = poligonos.obtener(sesion, solicitud.id)
        filas.append({"solicitud_id": solicitud.id, "folio": solicitudes.folio_de(sesion, solicitud.id).valor,
                      "programa": solicitud.programa.nombre, "municipio": solicitud.municipio.nombre,
                      "superficie_declarada_ha": poligonos._declarada_ha(solicitud),
                      "poligono": None if poligono is None else {
                          "superficie_calculada_ha": poligono.superficie_calculada_ha,
                          "elegible": poligono.elegible,
                          # HU-10.5: None si la validación de la Delegación está desactivada.
                          "validacion": poligono.validacion if poligonos.validacion_activa() else None}})
    return filas


@router.post("/coordenadas", summary="Lee un archivo de coordenadas (lat,lon por renglón)")
async def leer_coordenadas(archivo: UploadFile = File(...), _=Depends(requiere_permiso(CAPTURAR))):
    contenido = await archivo.read()
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise DatosInvalidos("El archivo debe ser texto (CSV o TXT) en UTF-8.")
    return {"vertices": poligonos.parsear_coordenadas(texto)}


@router.get("/solicitudes/{solicitud_id}")
def obtener(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    poligono = poligonos.obtener(sesion, solicitud.id)
    dictamen = dictamenes.obtener(sesion, solicitud.id)
    return {"solicitud_id": solicitud.id, "folio": solicitudes.folio_de(sesion, solicitud.id).valor
            if solicitudes.folio_de(sesion, solicitud.id) else None,
            "programa": solicitud.programa.nombre,
            # Ubicación declarada en la solicitud: centra el mapa del predio (HU-10).
            "municipio": solicitud.municipio.nombre,
            "localidad": (solicitud.datos_501 or {}).get("poblacion_localidad", ""),
            "predio": (solicitud.datos_501 or {}).get("predio_nombre", ""),
            "validar_zona": zonas.validar_zona_activa(),
            "validacion_activa": poligonos.validacion_activa(),
            "puntos_validacion": poligonos.PUNTOS_VALIDACION,
            "estado_solicitud": solicitud.estado,
            "dictamen_emitido": bool(dictamen and dictamen.estado == "emitido"),
            "superficie_declarada_ha": poligonos._declarada_ha(solicitud),
            "minimo_programa_ha": poligonos.MINIMOS_HA.get(solicitud.programa.clave),
            "poligono": _poligono_dict(sesion, poligono) if poligono else None}


@router.get("/solicitudes/{solicitud_id}/zona", summary="Municipio y zona cercana de la solicitud, para el mapa")
def zona(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
         sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    datos = solicitud.datos_501 or {}
    return zonas.zonas_de(solicitud.municipio.nombre, datos.get("poblacion_localidad", ""),
                          datos.get("predio_codigo_postal", ""))


@router.put("/solicitudes/{solicitud_id}", summary="Guarda el polígono y valida el predio")
def guardar(solicitud_id: int, entrada: PoligonoEntrada,
            usuario: Usuario = Depends(requiere_permiso(CAPTURAR)),
            sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    poligono = poligonos.registrar_poligono(sesion, solicitud, usuario,
                                            [v.model_dump() for v in entrada.vertices])
    return _poligono_dict(sesion, poligono)


@router.post("/solicitudes/{solicitud_id}/validacion",
             summary="HU-10.5: la Delegación valida el polígono o lo devuelve al técnico de campo")
def validar(solicitud_id: int, entrada: ValidacionEntrada,
            usuario: Usuario = Depends(requiere_permiso(VALIDAR)),
            sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    poligono = poligonos.validar_poligono(sesion, solicitud, usuario, entrada.decision, entrada.zona_correcta,
                                          entrada.trazo_correcto, entrada.observaciones)
    return _poligono_dict(sesion, poligono)
