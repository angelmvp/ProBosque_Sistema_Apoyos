"""HU-10: polígono georreferenciado del predio (captura manual de coordenadas)."""
from fastapi import APIRouter, Depends, File, UploadFile
from pydantic import BaseModel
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
CAPTURAR, VER = "poligonos.capturar", "poligonos.ver"


class Vertice(BaseModel):
    lat: float
    lon: float


class PoligonoEntrada(BaseModel):
    vertices: list[Vertice]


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
                          "elegible": poligono.elegible}})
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
    return {"solicitud_id": solicitud.id, "folio": solicitudes.folio_de(sesion, solicitud.id).valor
            if solicitudes.folio_de(sesion, solicitud.id) else None,
            "programa": solicitud.programa.nombre,
            # Ubicación declarada en la solicitud: centra el mapa del predio (HU-10).
            "municipio": solicitud.municipio.nombre,
            "localidad": (solicitud.datos_501 or {}).get("poblacion_localidad", ""),
            "predio": (solicitud.datos_501 or {}).get("predio_nombre", ""),
            "validar_zona": zonas.validar_zona_activa(),
            "superficie_declarada_ha": poligonos._declarada_ha(solicitud),
            "minimo_programa_ha": poligonos.MINIMOS_HA.get(solicitud.programa.clave),
            "poligono": poligonos.a_dict(poligono) if poligono else None}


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
    return poligonos.a_dict(poligono)
