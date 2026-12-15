"""HU-25: incumplimientos, suspensiones y bajas (Unidad Jurídica).

Una incidencia lleva causa, fecha de detección, descripción y evidencia obligatoria (HU-25-CA-2). La acción
es `suspension` (la solicitud pasa a `suspendida`) o `baja` (estado final). La suspensión se puede levantar con
motivo: es la única vuelta atrás que permite el ciclo de vida y queda en la bitácora. Una baja cancela las
ministraciones no pagadas (su monto se libera para la sustitución de HU-35) y agrega a la persona al catálogo
de incumplidos (HU-12 y HU-36).
"""
from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios.apoyos.modelos import CalculoApoyo, Ministracion
from app.servicios.archivos.almacenamiento import guardar_archivo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre.guardia import exigir_abierta
from app.servicios.cumplimiento.modelos import VerificacionCumplimiento
from app.servicios.incidencias.modelos import Incidencia
from app.servicios.juridico import servicio as juridico
from app.servicios.juridico.modelos import PersonaIncumplida
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.catalogo.modelos import Programa
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.resumen import dinero, folio_de, nombre_de, notificar_rol, obtener_solicitud

# Evidencia de la incidencia: de 1 a 3 archivos (fotos o PDF), en las ranuras de HU-20 (pedido del equipo).
MAX_EVIDENCIAS = 3
CAUSAS = {"no_firmo_en_plazo": "No firmó en plazo", "cumplimiento_menor_al_minimo": "Cumplimiento menor al mínimo",
          "documentacion_falsa": "Documentación falsa", "otra": "Otra"}
ACCIONES = {"suspension": "Suspensión del pago", "baja": "Baja"}
ESTADOS_REGISTRABLES = ("posible_incumplimiento", "suspendida", "contratada", "verificada")
# Una baja con pagos hechos obliga a reintegrar lo recibido en este plazo (días naturales desde la baja).
DIAS_REINTEGRO = 10
ORDEN_BANDEJA = {"posible_incumplimiento": 0, "suspendida": 1, "contratada": 2, "verificada": 3}


def obtener(sesion: Session, incidencia_id: int) -> Incidencia:
    incidencia = sesion.get(Incidencia, incidencia_id)
    if incidencia is None:
        raise NoEncontrado("La incidencia no existe.")
    return incidencia


def de_solicitud(sesion: Session, solicitud_id: int) -> list[Incidencia]:
    return list(sesion.scalars(select(Incidencia).where(Incidencia.solicitud_id == solicitud_id)
                               .order_by(Incidencia.id.desc())))


def monto_pagado(sesion: Session, solicitud_id: int) -> Decimal:
    return Decimal(sesion.scalar(select(func.coalesce(func.sum(Pago.monto), 0)).join(
        SolicitudPago, SolicitudPago.id == Pago.solicitud_pago_id).where(SolicitudPago.solicitud_id == solicitud_id)))


def reintegro(sesion: Session, solicitud_id: int) -> dict | None:
    """Aviso de reintegro: si la solicitud causó baja y ya recibió pagos, debe devolverlos en DIAS_REINTEGRO días."""
    baja = sesion.scalar(select(Incidencia).where(Incidencia.solicitud_id == solicitud_id, Incidencia.accion == "baja")
                         .order_by(Incidencia.id.desc()))
    if baja is None:
        return None
    monto = monto_pagado(sesion, solicitud_id)
    if monto <= 0:
        return None
    desde = baja.registrada_en.astimezone(ZONA).date() if baja.registrada_en else fecha_hoy()
    limite = desde + timedelta(days=DIAS_REINTEGRO)
    return {"monto": dinero(monto), "fecha_limite": limite, "dias": DIAS_REINTEGRO, "vencido": fecha_hoy() > limite,
            "aviso": f"Tu apoyo causó baja por incumplimiento. Debes reintegrar {_pesos(monto)} que ya recibiste "
                     f"en un plazo de {DIAS_REINTEGRO} días naturales, a más tardar el {limite.strftime('%d/%m/%Y')}."}


def _pesos(monto: Decimal) -> str:
    return f"${monto:,.2f}"


def _cancelar_pagos_pendientes(sesion: Session, solicitud_id: int) -> int:
    """Una baja cancela lo no pagado: ministraciones y solicitudes de pago en curso."""
    calculo = sesion.scalar(select(CalculoApoyo).where(CalculoApoyo.solicitud_id == solicitud_id))
    cancelados = 0
    if calculo is not None:
        for ministracion in sesion.scalars(select(Ministracion).where(Ministracion.calculo_id == calculo.id)):
            if ministracion.estado != "pagada":
                ministracion.estado = "cancelada"
                cancelados += 1
    for pago in sesion.scalars(select(SolicitudPago).where(SolicitudPago.solicitud_id == solicitud_id,
                                                           SolicitudPago.estado.in_(("solicitada", "vencida")))):
        pago.estado = "cancelada"
    return cancelados


def _agregar_a_incumplidos(sesion: Session, solicitud: Solicitud, causa: str, folio: str) -> None:
    ids = sorted(juridico.identificadores(solicitud))
    if not ids:
        return
    existente = sesion.scalar(select(PersonaIncumplida.id).where(PersonaIncumplida.identificador == ids[0],
                                                                 PersonaIncumplida.vigente.is_(True)))
    if existente is None:
        sesion.add(PersonaIncumplida(identificador=ids[0], nombre=nombre_de(solicitud), tipo="incumplimiento",
                                     motivo=f"Baja por incumplimiento ({CAUSAS[causa]}), solicitud {folio}."))


def registrar_incidencia(sesion: Session, solicitud_id: int, usuario: Usuario, datos: dict,
                         evidencias: list[tuple[str, bytes]]) -> Incidencia:
    solicitud = obtener_solicitud(sesion, solicitud_id)
    exigir_abierta(sesion, solicitud)
    if solicitud.estado not in ESTADOS_REGISTRABLES:
        raise Conflicto(f"No se registra una incidencia sobre una solicitud «{solicitud.estado}».")
    errores = []
    causa = (datos.get("causa") or "").strip()
    accion = (datos.get("accion") or "").strip()
    descripcion = (datos.get("descripcion") or "").strip()
    fecha = datos.get("fecha_deteccion")
    if causa not in CAUSAS:
        errores.append({"campo": "causa", "mensaje": "Elige una causa del catálogo."})
    if accion not in ACCIONES:
        errores.append({"campo": "accion", "mensaje": "La acción debe ser «suspension» o «baja»."})
    elif accion == "suspension" and solicitud.estado == "suspendida":
        errores.append({"campo": "accion", "mensaje": "La solicitud ya está suspendida: solo cabe la baja."})
    if fecha is None:
        errores.append({"campo": "fecha_deteccion", "mensaje": "Captura la fecha en que se detectó."})
    elif fecha > fecha_hoy():
        errores.append({"campo": "fecha_deteccion", "mensaje": "La fecha de detección no puede ser futura."})
    if not descripcion:
        errores.append({"campo": "descripcion", "mensaje": "Describe el incumplimiento."})
    if not evidencias:  # HU-25-CA-2
        errores.append({"campo": "evidencias", "mensaje": "La evidencia es obligatoria: adjunta al menos un archivo."})
    elif len(evidencias) > MAX_EVIDENCIAS:
        errores.append({"campo": "evidencias", "mensaje": f"Adjunta como máximo {MAX_EVIDENCIAS} archivos."})
    if errores:
        raise DatosInvalidos("La incidencia no es válida.", errores)
    ids = [guardar_archivo(sesion, nombre or "evidencia", contenido).id for nombre, contenido in evidencias]
    expediente = exp.de_solicitud(sesion, solicitud)
    for archivo_id in ids:
        exp.agregar_documento(sesion, expediente, archivo_id, "evidencia_incidencia", "Evidencia de incidencia")
    incidencia = Incidencia(solicitud_id=solicitud_id, causa=causa, fecha_deteccion=fecha, descripcion=descripcion,
                            accion=accion, estado_previo=solicitud.estado, evidencias=ids,
                            registrada_por_id=usuario.id, registrada_en=datetime.now(ZONA))
    sesion.add(incidencia)
    folio = folio_de(sesion, solicitud_id)
    for previa in de_solicitud(sesion, solicitud_id):
        if previa.estado == "vigente" and accion == "baja":
            previa.estado = "superada"
    if accion == "suspension":
        solicitud.estado = "suspendida"
        cuerpo = f"Folio {folio}: se suspendió el pago de su apoyo por «{CAUSAS[causa]}». {descripcion}"
    else:
        solicitud.estado = "baja"
        _cancelar_pagos_pendientes(sesion, solicitud_id)
        _agregar_a_incumplidos(sesion, solicitud, causa, folio)
        cuerpo = f"Folio {folio}: su apoyo causó baja por «{CAUSAS[causa]}». {descripcion}"
        pagado = monto_pagado(sesion, solicitud_id)
        if pagado > 0:
            limite = fecha_hoy() + timedelta(days=DIAS_REINTEGRO)
            cuerpo += (f" Debe reintegrar {_pesos(pagado)} ya recibidos en un plazo de {DIAS_REINTEGRO} días naturales, "
                       f"a más tardar el {limite.strftime('%d/%m/%Y')}.")
        for rol in ("direccion_general", "direccion_restauracion"):
            notificar_rol(sesion, rol, tipo="baja_registrada", solicitud_id=solicitud_id,
                          asunto=f"Baja registrada: {folio}",
                          cuerpo=f"Folio {folio}: se liberó el recurso; ya se puede aplicar la sustitución.")
    correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="incidencia", solicitud_id=solicitud_id,
                  asunto=f"Incidencia en su solicitud {folio}", cuerpo=cuerpo)
    registrar(sesion, accion="incidencia_registrada", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              detalle=f"{accion}: {causa}", usuario_id=usuario.id)
    exp.minuta_de_paso(sesion, expediente, f"Incidencia ({ACCIONES[accion]})", "incidencia", [
        f"Causa: {CAUSAS[causa]}.", f"Acción: {ACCIONES[accion]}.",
        f"Detectada el {fecha.strftime('%d/%m/%Y')}.", f"Descripción: {descripcion}"],
        " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno])),
        documentos=[f"Evidencia: {nombre or 'evidencia'}" for nombre, _ in evidencias])
    sesion.flush()
    return incidencia


def levantar(sesion: Session, incidencia_id: int, usuario: Usuario, motivo: str) -> Incidencia:
    """Levanta una suspensión con motivo. Es la única vuelta atrás: queda en la bitácora."""
    incidencia = obtener(sesion, incidencia_id)
    solicitud = obtener_solicitud(sesion, incidencia.solicitud_id)
    exigir_abierta(sesion, solicitud)
    if incidencia.accion != "suspension" or incidencia.estado != "vigente" or solicitud.estado != "suspendida":
        raise Conflicto("Solo se levanta una suspensión vigente.")
    if not (motivo or "").strip():
        raise DatosInvalidos("El motivo es obligatorio.",
                             [{"campo": "motivo", "mensaje": "Escribe por qué se levanta la suspensión."}])
    # Si venía de un posible incumplimiento vuelve a `contratada` (se debe verificar de nuevo); si no, a donde estaba.
    solicitud.estado = "contratada" if incidencia.estado_previo in ("posible_incumplimiento", "suspendida") \
        else incidencia.estado_previo
    incidencia.estado = "levantada"
    incidencia.motivo_levantamiento = motivo.strip()
    incidencia.levantada_por_id, incidencia.levantada_en = usuario.id, datetime.now(ZONA)
    folio = folio_de(sesion, solicitud.id)
    correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="suspension_levantada",
                  solicitud_id=solicitud.id, asunto=f"Se levantó la suspensión de su solicitud {folio}",
                  cuerpo=f"Folio {folio}: {incidencia.motivo_levantamiento}")
    registrar(sesion, accion="suspension_levantada", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              detalle=incidencia.motivo_levantamiento[:200], usuario_id=usuario.id)
    exp.minuta_de_paso(sesion, exp.de_solicitud(sesion, solicitud), "Levantamiento de la suspensión",
                       "levantamiento", [f"Motivo: {incidencia.motivo_levantamiento}"],
                       " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno])))
    sesion.flush()
    return incidencia


def _incidencia_dict(i: Incidencia) -> dict:
    return {"id": i.id, "causa": i.causa, "causa_texto": CAUSAS.get(i.causa, i.causa),
            "fecha_deteccion": i.fecha_deteccion, "descripcion": i.descripcion, "accion": i.accion,
            "accion_texto": ACCIONES.get(i.accion, i.accion), "estado": i.estado, "evidencias": len(i.evidencias or []),
            "registrada_en": i.registrada_en, "motivo_levantamiento": i.motivo_levantamiento}


def _fila(sesion: Session, solicitud: Solicitud) -> dict:
    verificacion = sesion.scalar(select(VerificacionCumplimiento).where(
        VerificacionCumplimiento.solicitud_id == solicitud.id).order_by(VerificacionCumplimiento.id.desc()))
    return {"solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
            "programa": solicitud.programa.nombre, "nombre": nombre_de(solicitud), "estado": solicitud.estado,
            "verificacion": None if verificacion is None else {
                "cumple": verificacion.cumple, "porcentaje": dinero(verificacion.porcentaje_cumplimiento),
                "minimo": dinero(verificacion.minimo_requerido)}}


def bandeja(sesion: Session, programa: str | None = None) -> dict:
    """Primero las `posible_incumplimiento` de HU-21, luego las suspendidas y el resto de las vigentes.
    `programa` (clave) filtra la lista de personas beneficiarias por programa."""
    consulta = select(Solicitud).where(Solicitud.estado.in_(ESTADOS_REGISTRABLES))
    if programa:
        consulta = consulta.join(Programa, Programa.id == Solicitud.programa_id).where(Programa.clave == programa)
    casos = list(sesion.scalars(consulta))
    casos.sort(key=lambda s: (ORDEN_BANDEJA[s.estado], s.id))
    return {"casos": [_fila(sesion, s) for s in casos],
            "registradas": [{**_incidencia_dict(i), "solicitud_id": i.solicitud_id,
                             "folio": folio_de(sesion, i.solicitud_id), "estado_solicitud":
                                 obtener_solicitud(sesion, i.solicitud_id).estado}
                            for i in sesion.scalars(select(Incidencia).order_by(Incidencia.id.desc()))
                            if not programa or obtener_solicitud(sesion, i.solicitud_id).programa.clave == programa]}


def detalle(sesion: Session, solicitud_id: int) -> dict:
    solicitud = obtener_solicitud(sesion, solicitud_id)
    return {**_fila(sesion, solicitud), "causas": [{"clave": k, "texto": v} for k, v in CAUSAS.items()],
            "acciones": [{"clave": k, "texto": v} for k, v in ACCIONES.items()],
            "puede_registrar": solicitud.estado in ESTADOS_REGISTRABLES,
            "incidencias": [_incidencia_dict(i) for i in de_solicitud(sesion, solicitud_id)],
            "reintegro": reintegro(sesion, solicitud_id)}
