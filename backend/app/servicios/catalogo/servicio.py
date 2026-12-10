"""Consultas del catálogo (SRV-06.1)."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import NoEncontrado
from app.servicios.catalogo.modelos import CodigoPostal, Municipio, Programa, Region


def listar_programas(sesion: Session) -> list[Programa]:
    return list(sesion.scalars(select(Programa).order_by(Programa.orden)))


def programa_por_clave(sesion: Session, clave: str) -> Programa:
    programa = sesion.scalar(select(Programa).where(Programa.clave == clave))
    if programa is None:
        raise NoEncontrado("El programa no existe.")
    return programa


def listar_regiones(sesion: Session) -> list[Region]:
    return list(sesion.scalars(select(Region).order_by(Region.id)))


def listar_municipios(sesion: Session, region_id: int | None = None) -> list[Municipio]:
    consulta = select(Municipio).order_by(Municipio.nombre)
    if region_id is not None:
        consulta = consulta.where(Municipio.region_id == region_id)
    return list(sesion.scalars(consulta))


def municipio_por_id(sesion: Session, municipio_id: int) -> Municipio:
    municipio = sesion.get(Municipio, municipio_id)
    if municipio is None:
        raise NoEncontrado("El municipio no existe.")
    return municipio


def region_por_id(sesion: Session, region_id: int) -> Region:
    region = sesion.get(Region, region_id)
    if region is None:
        raise NoEncontrado("La región no existe.")
    return region


# Nombres del catálogo SEPOMEX que difieren del catálogo de municipios del proyecto.
ALIAS_MUNICIPIOS = {
    "Acambay de Ruíz Castañeda": "Acambay",
    "Naucalpan de Juárez": "Naucalpan",
    "Soyaniquilpan de Juárez": "Soyaniquilpan",
}


def nombre_municipio(nombre: str) -> str:
    """Nombre del municipio como lo usa el proyecto (aplica los alias de SEPOMEX)."""
    return ALIAS_MUNICIPIOS.get(nombre, nombre)


def buscar_codigo_postal(sesion: Session, codigo_postal: str) -> dict | None:
    """Entidad, municipio y asentamientos de un código postal; None si no está en el catálogo."""
    filas = list(sesion.scalars(
        select(CodigoPostal).where(CodigoPostal.codigo_postal == codigo_postal.strip())
        .order_by(CodigoPostal.asentamiento)
    ))
    if not filas:
        return None
    return {
        "codigo_postal": filas[0].codigo_postal,
        "estado": filas[0].estado,
        "municipio": nombre_municipio(filas[0].municipio),
        "asentamientos": [fila.asentamiento for fila in filas],
    }


def municipio_en_catalogo_cp(sesion: Session, estado: str, municipio: str) -> bool:
    nombres = {municipio} | {original for original, alias in ALIAS_MUNICIPIOS.items() if alias == municipio}
    return sesion.scalar(select(CodigoPostal.id).where(
        CodigoPostal.estado == estado, CodigoPostal.municipio.in_(nombres)).limit(1)) is not None


def primer_codigo_postal(sesion: Session, estado: str, municipio: str) -> CodigoPostal | None:
    """Un código postal del municipio (para el autollenado de desarrollo)."""
    nombres = {municipio} | {original for original, alias in ALIAS_MUNICIPIOS.items() if alias == municipio}
    return sesion.scalar(select(CodigoPostal).where(
        CodigoPostal.estado == estado, CodigoPostal.municipio.in_(nombres))
        .order_by(CodigoPostal.codigo_postal, CodigoPostal.asentamiento).limit(1))
