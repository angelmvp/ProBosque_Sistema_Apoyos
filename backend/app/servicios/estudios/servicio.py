from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import DatosInvalidos, NoEncontrado
from app.servicios.archivos.almacenamiento import guardar_pdf
from app.servicios.autenticacion import servicio as autenticacion
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora import servicio as bitacora
from app.servicios.estudios.modelos import EstudioTecnico
from app.servicios.solicitudes import folios
from app.servicios.solicitudes.modelos import Solicitud

RHF = "restauracion_hidrologico_forestal"
# Flujo pedido por el equipo (2026-12-14): Delegación sube el estudio de cualquier solicitud RHF ya recibida y el técnico
# lo aprueba o devuelve. Se admite todo menos borrador, enviada (aún sin recibir) y los estados finales sin apoyo.
ESTADOS_PERMITIDOS = ("recibida", "dictaminada", "factible", "aprobada", "contratada", "verificada",
                      "posible_incumplimiento", "pagada")


def es_revisor(usuario: Usuario) -> bool:
    permisos = autenticacion.permisos_de(usuario)
    return "estudios.revisar" in permisos or "estudios.validar" in permisos


def accesible(sesion: Session, solicitud_id: int, usuario: Usuario) -> Solicitud:
    """La persona solicitante solo ve lo suyo; quien revisa o consulta por cargo ve todo."""
    s = solicitud_rhf(sesion, solicitud_id)
    if "solicitudes.gestionar_propias" in autenticacion.permisos_de(usuario) and s.solicitante_id != usuario.id:
        raise NoEncontrado("La solicitud no existe.")
    return s


def propias_para_subir(sesion: Session, usuario: Usuario) -> list[dict]:
    """Solicitudes RHF de la persona donde ya se puede subir el estudio, o todas las del técnico."""
    consulta = select(Solicitud).where(Solicitud.estado.in_(ESTADOS_PERMITIDOS))
    if "solicitudes.gestionar_propias" in autenticacion.permisos_de(usuario):
        consulta = consulta.where(Solicitud.solicitante_id == usuario.id)
    salida = []
    for s in sesion.scalars(consulta.order_by(Solicitud.id)):
        if s.programa.clave != RHF:
            continue
        f = folios.folio_de(sesion, s.id)
        salida.append({"solicitud_id": s.id, "folio": f.valor if f else s.prefolio or f"#{s.id}",
                       "municipio": s.municipio.nombre if getattr(s, "municipio", None) else ""})
    return salida


def solicitud_rhf(sesion: Session, solicitud_id: int) -> Solicitud:
    s = sesion.get(Solicitud, solicitud_id)
    if s is None:
        raise NoEncontrado("La solicitud no existe.")
    if s.programa.clave != RHF:
        raise DatosInvalidos("El estudio técnico por tercero solo aplica a Restauración Hidrológico-Forestal.")
    return s


def subir(sesion: Session, solicitud_id: int, usuario: Usuario, *, responsable: str, fecha_estudio: date,
          resumen: str, nombre: str, contenido: bytes) -> EstudioTecnico:
    s = accesible(sesion, solicitud_id, usuario)
    if s.estado not in ESTADOS_PERMITIDOS:
        raise DatosInvalidos("El estudio técnico se sube cuando la solicitud ya fue recibida por la Delegación.")
    if not responsable.strip():
        raise DatosInvalidos("Indica la persona o empresa responsable del estudio.")
    archivo = guardar_pdf(sesion, nombre, contenido)
    estudio = EstudioTecnico(solicitud_id=solicitud_id, archivo_id=archivo.id, responsable=responsable.strip(),
                             fecha_estudio=fecha_estudio, resumen=resumen.strip(), subido_por_id=usuario.id,
                             estado="pendiente_direccion")
    sesion.add(estudio)
    sesion.flush()
    bitacora.registrar(sesion, accion="estudio_tecnico.subir", recurso=f"solicitud:{solicitud_id}",
                       resultado="ok", usuario_id=usuario.id)
    return estudio


def de_solicitud(sesion: Session, solicitud_id: int) -> list[EstudioTecnico]:
    return list(sesion.scalars(select(EstudioTecnico).where(EstudioTecnico.solicitud_id == solicitud_id)
                               .order_by(EstudioTecnico.id.desc())))


def obtener(sesion: Session, estudio_id: int) -> EstudioTecnico:
    e = sesion.get(EstudioTecnico, estudio_id)
    if e is None:
        raise NoEncontrado("El estudio técnico no existe.")
    return e


def validar_direccion(sesion: Session, estudio: EstudioTecnico, usuario: Usuario) -> EstudioTecnico:
    """Dirección valida el estudio y con eso se manda al técnico para su revisión."""
    if estudio.estado != "pendiente_direccion":
        raise DatosInvalidos("El estudio ya fue validado por Dirección.")
    estudio.estado = "pendiente"
    bitacora.registrar(sesion, accion="estudio_tecnico.validar_direccion", recurso=f"estudio:{estudio.id}",
                       resultado="ok", usuario_id=usuario.id)
    return estudio


def revisar(sesion: Session, estudio: EstudioTecnico, usuario: Usuario, *, aprobado: bool,
            observaciones: str) -> EstudioTecnico:
    if estudio.estado != "pendiente":
        raise DatosInvalidos("El estudio ya fue revisado.")
    if not aprobado and not observaciones.strip():
        raise DatosInvalidos("Escribe las observaciones para devolver el estudio.")
    estudio.estado = "aprobado" if aprobado else "observado"
    estudio.observaciones_tecnico = observaciones.strip()
    estudio.revisado_por_id = usuario.id
    estudio.revisado_en = datetime.now(timezone.utc)
    bitacora.registrar(sesion, accion="estudio_tecnico.revisar", recurso=f"estudio:{estudio.id}",
                       resultado=estudio.estado, usuario_id=usuario.id)
    return estudio


def a_dict(e: EstudioTecnico) -> dict:
    return {"id": e.id, "solicitud_id": e.solicitud_id, "archivo_id": e.archivo_id, "responsable": e.responsable,
            "fecha_estudio": e.fecha_estudio.isoformat(), "resumen": e.resumen, "estado": e.estado,
            "observaciones_tecnico": e.observaciones_tecnico,
            "revisado_en": e.revisado_en.isoformat() if e.revisado_en else None}
