"""HU-14: propuesta de priorización de una convocatoria y su envío al comité."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA
from app.servicios import programas
from app.servicios.apoyos import calculo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.priorizacion import asignacion, puntaje as puntajes
from app.servicios.priorizacion.modelos import Priorizacion, PriorizacionItem, Puntaje
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.solicitudes import folios
from app.servicios.solicitudes.modelos import Solicitud


def dinero(valor: Decimal | None) -> str | None:
    return None if valor is None else str(calculo.redondear(Decimal(valor)))


def convocatoria(sesion: Session, publicacion_id: int) -> Publicacion:
    publicacion = sesion.get(Publicacion, publicacion_id)
    if publicacion is None or publicacion.publicada_en is None:
        raise NoEncontrado("La convocatoria no existe.")
    return publicacion


def obtener(sesion: Session, publicacion_id: int) -> Priorizacion | None:
    return sesion.scalar(select(Priorizacion).where(Priorizacion.publicacion_id == publicacion_id))


def factibles(sesion: Session, publicacion_id: int) -> list[Solicitud]:
    return list(sesion.scalars(select(Solicitud).where(
        Solicitud.publicacion_id == publicacion_id, Solicitud.estado == "factible").order_by(Solicitud.id)))


def datos_completos(publicacion: Publicacion) -> bool:
    # SAH y MFS no usan la tarifa de la convocatoria: su monto sale de la cuenca o de la modalidad.
    if publicacion.programa.clave in programas.NUEVOS:
        return publicacion.presupuesto_total is not None
    return None not in (publicacion.presupuesto_total, publicacion.tarifa_por_ha)


def resumen_convocatoria(sesion: Session, publicacion: Publicacion) -> dict:
    lista = factibles(sesion, publicacion.id)
    priorizacion = obtener(sesion, publicacion.id)
    con_puntaje = sum(1 for s in lista if puntajes.obtener(sesion, s.id) is not None)
    return {"id": publicacion.id, "titulo": publicacion.titulo, "programa": publicacion.programa.nombre,
            "programa_clave": publicacion.programa.clave,
            "presupuesto_total": dinero(publicacion.presupuesto_total),
            "tarifa_por_ha": dinero(publicacion.tarifa_por_ha), "datos_completos": datos_completos(publicacion),
            "factibles": len(lista), "con_puntaje": con_puntaje,
            "propuesta": priorizacion.estado if priorizacion else None}


def convocatorias(sesion: Session) -> list[dict]:
    """Convocatorias publicadas que ya tienen solicitudes factibles o una propuesta."""
    filas = []
    for publicacion in sesion.scalars(select(Publicacion).where(Publicacion.publicada_en.is_not(None))
                                      .order_by(Publicacion.id.desc())):
        resumen = resumen_convocatoria(sesion, publicacion)
        if resumen["factibles"] or resumen["propuesta"]:
            filas.append(resumen)
    return filas


def _nombre(solicitud: Solicitud) -> str:
    from app.servicios.solicitudes.servicio import _nombre_completo_502
    return _nombre_completo_502(solicitud.datos_502 or {}, solicitud.datos_501 or {})


def puntajes_de_convocatoria(sesion: Session, publicacion_id: int) -> list[dict]:
    salida = []
    for solicitud in factibles(sesion, publicacion_id):
        puntaje = puntajes.obtener(sesion, solicitud.id)
        folio = folios.folio_de(sesion, solicitud.id)
        salida.append({"solicitud_id": solicitud.id, "folio": folio.valor if folio else None,
                       "nombre": _nombre(solicitud), "puntaje": puntajes.a_dict(puntaje) if puntaje else None})
    return salida


def calcular_todos(sesion: Session, publicacion_id: int, usuario: Usuario) -> list[dict]:
    for solicitud in factibles(sesion, publicacion_id):
        puntajes.calcular(sesion, solicitud, usuario)
    return puntajes_de_convocatoria(sesion, publicacion_id)


def generar(sesion: Session, publicacion_id: int, usuario: Usuario) -> Priorizacion:
    """Genera (o regenera, mientras no se envíe al comité) la propuesta de la convocatoria."""
    publicacion = convocatoria(sesion, publicacion_id)
    if not datos_completos(publicacion):
        raise Conflicto("La convocatoria no tiene presupuesto y tarifa: no se puede priorizar.")
    priorizacion = obtener(sesion, publicacion_id)
    if priorizacion is not None and priorizacion.estado != "propuesta":
        raise Conflicto("La propuesta ya se envió al comité y no se puede regenerar.")
    lista = factibles(sesion, publicacion_id)
    if not lista:
        raise Conflicto("La convocatoria no tiene solicitudes factibles para priorizar.")
    candidatas = []
    for solicitud in lista:
        if puntajes.obtener(sesion, solicitud.id) is None:
            puntajes.calcular(sesion, solicitud, usuario)
        if solicitud.monto_solicitado is None:
            solicitud.monto_solicitado = calculo.monto_para_solicitud(sesion, solicitud)
        puntaje = puntajes.obtener(sesion, solicitud.id)
        candidatas.append(asignacion.Candidata(
            solicitud.id, puntaje.total, solicitud.recibida_en, folios.folio_de(sesion, solicitud.id).valor,
            Decimal(solicitud.monto_solicitado or 0)))
    filas = asignacion.asignar(candidatas, Decimal(publicacion.presupuesto_total))
    if priorizacion is None:
        priorizacion = Priorizacion(publicacion_id=publicacion_id, generada_por_id=usuario.id,
                                    presupuesto_total=publicacion.presupuesto_total)
        sesion.add(priorizacion)
        sesion.flush()
    else:  # se reemplaza al regenerar
        for item in sesion.scalars(select(PriorizacionItem).where(
                PriorizacionItem.priorizacion_id == priorizacion.id)):
            sesion.delete(item)
        priorizacion.presupuesto_total = publicacion.presupuesto_total
        priorizacion.monto_autorizado = None  # una propuesta nueva parte del presupuesto publicado
        priorizacion.generada_por_id, priorizacion.generada_en = usuario.id, datetime.now(ZONA)
        sesion.flush()
    for fila in filas:
        sesion.add(PriorizacionItem(
            priorizacion_id=priorizacion.id, solicitud_id=fila.solicitud_id, posicion=fila.posicion,
            puntaje=fila.puntaje, monto=fila.monto, resultado_propuesto=fila.resultado, motivo=fila.motivo,
            orden_lista_espera=fila.orden_lista_espera, presupuesto_restante=fila.presupuesto_restante))
    sesion.flush()
    registrar(sesion, accion="propuesta_generada", recurso=f"convocatoria:{publicacion_id}",
              resultado="exitoso", detalle=f"{len(filas)} solicitudes", usuario_id=usuario.id)
    return priorizacion


def monto_del_corte(priorizacion: Priorizacion) -> Decimal:
    """Dinero con el que se hace el corte: el autorizado por el comité, o el presupuesto publicado si no hay."""
    return Decimal(priorizacion.monto_autorizado if priorizacion.monto_autorizado is not None
                   else priorizacion.presupuesto_total)


def recalcular_corte(sesion: Session, priorizacion: Priorizacion, monto, usuario: Usuario) -> list[PriorizacionItem]:
    """Cambia el monto autorizado para el corte (puede superar el presupuesto publicado) y recalcula qué solicitudes
    caben, respetando puntaje y prelación. No toca el presupuesto de la convocatoria (queda como dato original)."""
    try:
        monto = Decimal(str(monto))
        if not monto.is_finite():
            raise ValueError
        monto = calculo.redondear(monto)
    except Exception:
        raise DatosInvalidos("El monto autorizado no es válido.",
                             [{"campo": "monto_autorizado", "mensaje": "Escribe un monto numérico."}])
    if monto < 0:
        raise DatosInvalidos("El monto autorizado no es válido.",
                             [{"campo": "monto_autorizado", "mensaje": "No puede ser negativo."}])
    lista = items(sesion, priorizacion)
    candidatas = []
    for item in lista:
        solicitud = sesion.get(Solicitud, item.solicitud_id)
        candidatas.append(asignacion.Candidata(item.solicitud_id, item.puntaje, solicitud.recibida_en,
                                               folios.folio_de(sesion, item.solicitud_id).valor, Decimal(item.monto)))
    por_solicitud = {fila.solicitud_id: fila for fila in asignacion.asignar(candidatas, monto)}
    for item in lista:
        fila = por_solicitud[item.solicitud_id]
        item.posicion, item.resultado_propuesto, item.motivo = fila.posicion, fila.resultado, fila.motivo
        item.orden_lista_espera, item.presupuesto_restante = fila.orden_lista_espera, fila.presupuesto_restante
    anterior = monto_del_corte(priorizacion)
    priorizacion.monto_autorizado = monto
    priorizacion.monto_autorizado_por_id, priorizacion.monto_autorizado_en = usuario.id, datetime.now(ZONA)
    sesion.flush()
    registrar(sesion, accion="monto_corte_autorizado", recurso=f"convocatoria:{priorizacion.publicacion_id}",
              resultado="exitoso", usuario_id=usuario.id,
              detalle=f"antes {anterior} · autorizado {monto} · publicado {priorizacion.presupuesto_total}")
    return items(sesion, priorizacion)


def cambiar_monto_de_la_propuesta(sesion: Session, publicacion_id: int, monto, usuario: Usuario) -> Priorizacion:
    """HU-14: cambia el monto del corte mientras la propuesta no se envíe al comité (MONTO_CORTE_EDITABLE)."""
    if not obtener_configuracion().monto_corte_editable:
        raise Conflicto("El monto del corte no se puede cambiar: se usa el presupuesto de la convocatoria.")
    priorizacion = obtener(sesion, publicacion_id)
    if priorizacion is None:
        raise Conflicto("Primero hay que generar la propuesta.")
    if priorizacion.estado != "propuesta":
        raise Conflicto("La propuesta ya se envió al comité.")
    recalcular_corte(sesion, priorizacion, monto, usuario)
    return priorizacion


def items(sesion: Session, priorizacion: Priorizacion) -> list[PriorizacionItem]:
    return list(sesion.scalars(select(PriorizacionItem).where(
        PriorizacionItem.priorizacion_id == priorizacion.id).order_by(PriorizacionItem.posicion)))


def a_dict(sesion: Session, priorizacion: Priorizacion) -> dict:
    lista = items(sesion, priorizacion)
    asignadas = [i for i in lista if i.resultado_propuesto == "asignada"]
    filas = []
    for item in lista:
        solicitud = sesion.get(Solicitud, item.solicitud_id)
        folio = folios.folio_de(sesion, item.solicitud_id)
        filas.append({"solicitud_id": item.solicitud_id, "posicion": item.posicion,
                      "folio": folio.valor if folio else None, "nombre": _nombre(solicitud),
                      "puntaje": item.puntaje, "monto": dinero(item.monto),
                      "resultado_propuesto": item.resultado_propuesto, "motivo": item.motivo,
                      "orden_lista_espera": item.orden_lista_espera,
                      "presupuesto_restante": dinero(item.presupuesto_restante)})
    return {"id": priorizacion.id, "publicacion_id": priorizacion.publicacion_id, "estado": priorizacion.estado,
            "presupuesto_total": dinero(priorizacion.presupuesto_total),
            "presupuesto_publicado": dinero(priorizacion.presupuesto_total),
            "monto_autorizado": dinero(monto_del_corte(priorizacion)),
            "monto_editable": obtener_configuracion().monto_corte_editable and priorizacion.estado == "propuesta",
            "generada_en": priorizacion.generada_en,
            "enviada_en": priorizacion.enviada_en,
            "total_asignado": dinero(sum((i.monto for i in asignadas), Decimal("0"))),
            "asignadas": len(asignadas), "items": filas,
            "valores_de_referencia": True, "nota": puntajes.NOTA_REFERENCIA}


def enviar_al_comite(sesion: Session, publicacion_id: int, usuario: Usuario) -> Priorizacion:
    priorizacion = obtener(sesion, publicacion_id)
    if priorizacion is None:
        raise Conflicto("Primero hay que generar la propuesta.")
    if priorizacion.estado != "propuesta":
        raise Conflicto("La propuesta ya se envió al comité.")
    lista = items(sesion, priorizacion)
    if not lista:
        raise Conflicto("La propuesta no tiene solicitudes.")
    for item in lista:  # HU-13-CA-5: el puntaje se congela al enviar
        puntaje = puntajes.obtener(sesion, item.solicitud_id)
        if puntaje is not None:
            puntaje.congelado = True
    priorizacion.estado = "enviada_comite"
    priorizacion.enviada_en = datetime.now(ZONA)
    sesion.flush()
    registrar(sesion, accion="propuesta_enviada_comite", recurso=f"convocatoria:{publicacion_id}",
              resultado="exitoso", detalle=f"{len(lista)} solicitudes", usuario_id=usuario.id)
    return priorizacion
