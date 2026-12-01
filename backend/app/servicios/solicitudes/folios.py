"""Prefolio y folio: consecutivo por programa y año, con mínimo de 2 dígitos.

Prefolio (al crear el borrador): PRE-<CLAVE><AÑO>-<NN>, p. ej. PRE-CC2026-01.
Folio (al recibir):               <CLAVE><AÑO>-<NN>,     p. ej. CC2026-01.
El año es el de la convocatoria a la que aplica la solicitud.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.servicios.catalogo.modelos import Programa
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.solicitudes.modelos import ContadorFolio, Folio, Solicitud

ZONA = ZoneInfo("America/Mexico_City")


def clave_corta(programa: Programa) -> str:
    return programa.clave_corta or programa.clave[:3].upper()


def anio_de(sesion: Session, solicitud: Solicitud) -> int:
    """Año de la convocatoria a la que aplica la solicitud (o el año de creación, en datos viejos)."""
    if solicitud.publicacion_id is not None:
        convocatoria = sesion.get(Publicacion, solicitud.publicacion_id)
        if convocatoria is not None:
            return convocatoria.vigencia_inicio.year
    return (solicitud.creada_en or datetime.now(ZONA)).year


def formatear(programa: Programa, anio: int, consecutivo: int, *, pre: bool = False) -> str:
    base = f"{clave_corta(programa)}{anio}-{consecutivo:02d}"
    return f"PRE-{base}" if pre else base


def _siguiente(sesion: Session, programa_id: int, anio: int, tipo: str) -> int:
    """Incremento atómico: el upsert bloquea la fila del contador hasta el commit, así que dos
    solicitudes simultáneas nunca reciben el mismo consecutivo y un rollback no deja huecos."""
    return sesion.execute(
        pg_insert(ContadorFolio)
        .values(programa_id=programa_id, anio=anio, tipo=tipo, consecutivo=1)
        .on_conflict_do_update(
            index_elements=[ContadorFolio.programa_id, ContadorFolio.anio, ContadorFolio.tipo],
            set_={"consecutivo": ContadorFolio.consecutivo + 1},
        )
        .returning(ContadorFolio.consecutivo)
    ).scalar_one()


def asignar_prefolio(sesion: Session, solicitud: Solicitud) -> str:
    anio = anio_de(sesion, solicitud)
    consecutivo = _siguiente(sesion, solicitud.programa_id, anio, "pre")
    solicitud.prefolio = formatear(solicitud.programa, anio, consecutivo, pre=True)
    return solicitud.prefolio


def folio_de(sesion: Session, solicitud_id: int) -> Folio | None:
    return sesion.scalar(select(Folio).where(Folio.solicitud_id == solicitud_id))


def crear_folio(sesion: Session, solicitud: Solicitud) -> Folio:
    sesion.execute(select(Solicitud.id).where(Solicitud.id == solicitud.id).with_for_update())
    existente = folio_de(sesion, solicitud.id)
    if existente:
        return existente
    anio = anio_de(sesion, solicitud)
    consecutivo = _siguiente(sesion, solicitud.programa_id, anio, "folio")
    folio = Folio(programa_id=solicitud.programa_id, anio=anio, consecutivo=consecutivo,
                  solicitud_id=solicitud.id, valor=formatear(solicitud.programa, anio, consecutivo))
    sesion.add(folio)
    sesion.flush()
    return folio
