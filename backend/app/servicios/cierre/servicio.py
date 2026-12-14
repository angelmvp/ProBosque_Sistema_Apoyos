"""HU-26: cierre del ejercicio de una convocatoria. Una vez cerrada, no admite más operaciones (409)."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, NoEncontrado
from app.nucleo.tiempo import ZONA
from app.servicios.archivos.almacenamiento import guardar_pdf
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre import padron
from app.servicios.cierre.modelos import CierreConvocatoria
from app.servicios.expedientes.modelos import Expediente
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.priorizacion.modelos import Priorizacion
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf
from app.servicios.solicitudes.resumen import dinero, folio_de
from app.servicios.sustituciones.modelos import Sustitucion

ESTADOS_QUE_BLOQUEAN = ("posible_incumplimiento", "suspendida")
# HU-26 (2026-12-13): una solicitud que sigue su trámite no se deja atrás; hay que concluirla o darla de baja.
ESTADOS_SIN_CONCLUIR = ("aprobada", "contratada", "verificada")
FINALES = ("concluida", "baja", "no_aprobada", "no_procedente", "desechada", "lista_espera")


def convocatoria(sesion: Session, publicacion_id: int) -> Publicacion:
    publicacion = sesion.get(Publicacion, publicacion_id)
    if publicacion is None:
        raise NoEncontrado("La convocatoria no existe.")
    return publicacion


def cierre_de(sesion: Session, publicacion_id: int) -> CierreConvocatoria | None:
    return sesion.scalar(select(CierreConvocatoria).where(CierreConvocatoria.publicacion_id == publicacion_id))


def _solicitudes(sesion: Session, publicacion_id: int) -> list[Solicitud]:
    return list(sesion.scalars(select(Solicitud).where(Solicitud.publicacion_id == publicacion_id,
                                                       Solicitud.estado != "borrador").order_by(Solicitud.id)))


def bloqueos(sesion: Session, publicacion_id: int) -> list[dict]:
    """HU-26-CA-2: pagos por atender, casos sin resolver y solicitudes sin concluir."""
    filas = []
    for solicitud in _solicitudes(sesion, publicacion_id):
        folio = folio_de(sesion, solicitud.id) or solicitud.prefolio
        if solicitud.estado in ESTADOS_QUE_BLOQUEAN:
            filas.append({"folio": folio, "motivo": f"Caso «{solicitud.estado.replace('_', ' ')}» sin resolver."})
        if solicitud.estado in ESTADOS_SIN_CONCLUIR:
            filas.append({"folio": folio, "motivo": f"Sigue en trámite («{solicitud.estado}»): hay que concluirla "
                                                    "o darla de baja antes de cerrar."})
        pendientes = sesion.scalar(select(func.count(SolicitudPago.id)).where(
            SolicitudPago.solicitud_id == solicitud.id, SolicitudPago.estado.in_(("solicitada", "vencida"))))
        if pendientes:
            filas.append({"folio": folio, "motivo": f"Tiene {pendientes} solicitud(es) de pago sin pagar."})
    return filas


def resumen(sesion: Session, publicacion_id: int) -> dict:
    solicitudes = _solicitudes(sesion, publicacion_id)
    cuenta: dict[str, int] = {}
    for solicitud in solicitudes:
        cuenta[solicitud.estado] = cuenta.get(solicitud.estado, 0) + 1
    ids = [s.id for s in solicitudes]
    pagado = sesion.scalar(select(func.coalesce(func.sum(Pago.monto), 0)).join(
        SolicitudPago, SolicitudPago.id == Pago.solicitud_pago_id).where(SolicitudPago.solicitud_id.in_(ids))) \
        if ids else 0
    bajas_con_pago = [s for s in solicitudes if s.estado == "baja" and sesion.scalar(
        select(func.count(Pago.id)).join(SolicitudPago, SolicitudPago.id == Pago.solicitud_pago_id).where(
            SolicitudPago.solicitud_id == s.id))]
    sustituciones = sesion.scalar(select(func.count(Sustitucion.id)).where(
        Sustitucion.baja_solicitud_id.in_(ids))) if ids else 0
    return {
        "beneficiarias": cuenta.get("pagada", 0) + cuenta.get("concluida", 0), "sustituciones": sustituciones,
        "monto_pagado": dinero(Decimal(pagado)), "bajas": cuenta.get("baja", 0),
        "reintegros_pendientes": len(bajas_con_pago),  # solo se cuentan; HU-34 queda fuera
        "lista_espera_no_atendida": cuenta.get("lista_espera", 0), "no_aprobadas": cuenta.get("no_aprobada", 0),
        "no_procedentes": cuenta.get("no_procedente", 0), "desechadas": cuenta.get("desechada", 0),
        "sin_concluir": sum(cuenta.get(e, 0) for e in ("aprobada", "contratada", "verificada")),
        "por_estado": cuenta,
    }


def contexto(sesion: Session, publicacion_id: int) -> dict:
    publicacion = convocatoria(sesion, publicacion_id)
    cierre = cierre_de(sesion, publicacion_id)
    return {"id": publicacion.id, "titulo": publicacion.titulo, "programa": publicacion.programa.nombre,
            "cerrada": cierre is not None, "cerrada_en": cierre.cerrado_en if cierre else None,
            "bloqueos": [] if cierre else bloqueos(sesion, publicacion_id),
            "resumen": cierre.resumen if cierre else resumen(sesion, publicacion_id),
            "tiene_pdf": bool(cierre and cierre.archivo_id)}


def cerrar(sesion: Session, publicacion_id: int, usuario: Usuario) -> CierreConvocatoria:
    publicacion = convocatoria(sesion, publicacion_id)
    if cierre_de(sesion, publicacion_id) is not None:
        raise Conflicto("La convocatoria ya está cerrada.")
    pendientes = bloqueos(sesion, publicacion_id)
    if pendientes:
        raise Conflicto("No se puede cerrar la convocatoria: " + " ".join(
            f"{b['folio']}: {b['motivo']}" for b in pendientes))
    for solicitud in _solicitudes(sesion, publicacion_id):
        if solicitud.estado == "pagada":
            solicitud.estado = "concluida"
            padron.registrar_refrendo(sesion, solicitud, publicacion)
    sesion.flush()
    datos = resumen(sesion, publicacion_id)
    ahora = datetime.now(ZONA)
    lineas = ["PROBOSQUE - RESULTADOS DEL CIERRE DEL EJERCICIO (documento de demostración)",
              f"Convocatoria: {publicacion.titulo} ({publicacion.programa.nombre})",
              f"Fecha de cierre: {ahora.strftime('%d/%m/%Y %H:%M')}",
              f"Personas beneficiarias: {datos['beneficiarias']}", f"Monto pagado: ${datos['monto_pagado']}",
              f"Bajas: {datos['bajas']}    Sustituciones aplicadas: {datos['sustituciones']}",
              f"Reintegros pendientes (solo conteo): {datos['reintegros_pendientes']}",
              f"Lista de espera no atendida: {datos['lista_espera_no_atendida']}",
              f"No aprobadas: {datos['no_aprobadas']}    No procedentes: {datos['no_procedentes']}    "
              f"Desechadas: {datos['desechadas']}", f"Sin concluir: {datos['sin_concluir']}"]
    archivo = guardar_pdf(sesion, f"cierre-convocatoria-{publicacion_id}.pdf", construir_pdf(lineas, [
        (" ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno])),
         "Cerró la convocatoria")]))
    cierre = CierreConvocatoria(publicacion_id=publicacion_id, resumen=datos, cerrado_por_id=usuario.id,
                                cerrado_en=ahora, archivo_id=archivo.id)
    sesion.add(cierre)
    quien = " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))
    for solicitud in _solicitudes(sesion, publicacion_id):
        expediente = sesion.scalar(select(Expediente).where(Expediente.solicitud_id == solicitud.id))
        if expediente is None:
            continue
        pagado = sesion.scalar(select(func.coalesce(func.sum(Pago.monto), 0)).join(
            SolicitudPago, SolicitudPago.id == Pago.solicitud_pago_id).where(SolicitudPago.solicitud_id == solicitud.id))
        exp.minuta_de_paso(sesion, expediente, "Cierre del ejercicio", "cierre", [
            f"Convocatoria: {publicacion.titulo}.", f"Resultado final: {solicitud.estado.replace('_', ' ')}.",
            f"Total pagado: ${dinero(Decimal(pagado))}."], quien)
    registrar(sesion, accion="convocatoria_cerrada", recurso=f"convocatoria:{publicacion_id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return cierre


def archivo_id(sesion: Session, publicacion_id: int) -> int:
    cierre = cierre_de(sesion, publicacion_id)
    if cierre is None or not cierre.archivo_id:
        raise NoEncontrado("La convocatoria todavía no está cerrada.")
    return cierre.archivo_id


def convocatorias(sesion: Session) -> list[dict]:
    """Convocatorias con acta del comité emitida (ya tienen solicitudes que avanzan hacia el pago)."""
    ids = list(sesion.scalars(select(Priorizacion.publicacion_id).where(Priorizacion.estado == "cerrada")
                              .order_by(Priorizacion.publicacion_id.desc())))
    filas = []
    for publicacion_id in ids:
        publicacion = convocatoria(sesion, publicacion_id)
        cierre = cierre_de(sesion, publicacion_id)
        filas.append({"id": publicacion_id, "titulo": publicacion.titulo, "programa": publicacion.programa.nombre,
                      "cerrada": cierre is not None, "cerrada_en": cierre.cerrado_en if cierre else None,
                      "bloqueos": 0 if cierre else len(bloqueos(sesion, publicacion_id))})
    return filas
