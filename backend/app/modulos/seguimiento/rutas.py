"""HU-08: faltantes con plazo en días hábiles, avisos por correo y vencimiento."""
from datetime import date

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import AccesoDenegado, NoEncontrado
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.seguimiento import requerimientos
from app.servicios.seguimiento.modelos import DiaInhabil, Notificacion, Requerimiento
from app.servicios.seguimiento.plazos import inhabiles
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud

router = APIRouter(prefix="/api/seguimiento", tags=["Seguimiento de faltantes"])
PERMISO_DELEGACION = "solicitudes.recibir"
PERMISO_SOLICITANTE = "solicitudes.gestionar_propias"


class DiaInhabilEntrada(BaseModel):
    fecha: date
    descripcion: str = Field(default="", max_length=160)


def _fila(sesion: Session, solicitud: Solicitud, requerimiento: Requerimiento, no_habiles) -> dict:
    folio = solicitudes.folio_de(sesion, solicitud.id)
    persona = solicitud.solicitante
    return {
        "solicitud_id": solicitud.id, "prefolio": solicitud.prefolio,
        "folio": folio.valor if folio else None, "programa": solicitud.programa.nombre,
        "solicitante": " ".join(filter(None, [persona.nombre, persona.apellido_paterno,
                                              persona.apellido_materno])),
        "estado_solicitud": solicitud.estado,
        **requerimientos.etiqueta(requerimiento, no_habiles),
    }


@router.get("/plazos", summary="Seguimiento de plazos de la delegación")
def plazos(usuario: Usuario = Depends(requiere_permiso(PERMISO_DELEGACION)),
           sesion: Session = Depends(obtener_sesion)):
    requerimientos.vencer(sesion)
    no_habiles = inhabiles(sesion)
    filas = []
    for requerimiento in sesion.scalars(select(Requerimiento).order_by(Requerimiento.fecha_limite)):
        solicitud = sesion.get(Solicitud, requerimiento.solicitud_id)
        if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
            continue
        filas.append(_fila(sesion, solicitud, requerimiento, no_habiles))
    return filas


@router.post("/vencimientos", summary="Procesa los plazos vencidos")
def procesar_vencimientos(usuario: Usuario = Depends(requiere_permiso(PERMISO_DELEGACION)),
                          sesion: Session = Depends(obtener_sesion)):
    afectadas = [s for s in requerimientos.vencer(sesion)
                 if usuario.region_id is None or s.region_id == usuario.region_id]
    return {"desechadas": [{"id": s.id, "prefolio": s.prefolio, "estado": s.estado} for s in afectadas]}


@router.get("/solicitudes/{solicitud_id}/requerimiento",
            summary="Faltantes y fecha límite de mi solicitud")
def requerimiento_de_mi_solicitud(solicitud_id: int,
                                  usuario: Usuario = Depends(requiere_permiso(PERMISO_SOLICITANTE)),
                                  sesion: Session = Depends(obtener_sesion)):
    solicitud = solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    requerimientos.vencer(sesion, solicitud.id)
    requerimiento = requerimientos.ultimo_de(sesion, solicitud.id)
    return {"estado_solicitud": solicitud.estado,
            "requerimiento": requerimientos.etiqueta(requerimiento, inhabiles(sesion))
            if requerimiento else None}


@router.post("/solicitudes/{solicitud_id}/reenviar", summary="Reenvía la solicitud con los faltantes repuestos")
def reenviar(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PERMISO_SOLICITANTE)),
             sesion: Session = Depends(obtener_sesion)):
    solicitud = solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    requerimientos.reenviar(sesion, solicitud, usuario)
    return {"estado_solicitud": solicitud.estado}


@router.get("/notificaciones", summary="Mis avisos")
def mis_notificaciones(usuario: Usuario = Depends(requiere_permiso(PERMISO_SOLICITANTE)),
                       sesion: Session = Depends(obtener_sesion)):
    avisos = sesion.scalars(select(Notificacion).where(Notificacion.destinatario == usuario.correo)
                            .order_by(Notificacion.id.desc()))
    return [{"id": a.id, "solicitud_id": a.solicitud_id, "tipo": a.tipo, "asunto": a.asunto,
             "cuerpo": a.cuerpo, "creada_en": a.creada_en} for a in avisos]


@router.get("/dias-inhabiles", summary="Calendario de días inhábiles")
def dias_inhabiles(_=Depends(requiere_permiso(PERMISO_DELEGACION)), sesion: Session = Depends(obtener_sesion)):
    return [{"fecha": d.fecha, "descripcion": d.descripcion}
            for d in sesion.scalars(select(DiaInhabil).order_by(DiaInhabil.fecha))]


@router.put("/dias-inhabiles", summary="Agrega o actualiza un día inhábil")
def agregar_dia_inhabil(entrada: DiaInhabilEntrada,
                        _=Depends(requiere_permiso("publicaciones.gestionar")),
                        sesion: Session = Depends(obtener_sesion)):
    dia = sesion.get(DiaInhabil, entrada.fecha) or DiaInhabil(fecha=entrada.fecha)
    dia.descripcion = entrada.descripcion
    sesion.add(dia)
    sesion.flush()
    return {"fecha": dia.fecha, "descripcion": dia.descripcion}


@router.delete("/dias-inhabiles/{fecha}", status_code=204, summary="Quita un día inhábil")
def quitar_dia_inhabil(fecha: date, _=Depends(requiere_permiso("publicaciones.gestionar")),
                       sesion: Session = Depends(obtener_sesion)):
    dia = sesion.get(DiaInhabil, fecha)
    if dia is None:
        raise NoEncontrado("El día no está en el calendario.")
    sesion.delete(dia)
