"""HU-23 y HU-24: solicitud de pago por ministración (Dirección) y registro del pago (Finanzas).

Medios: `cheque` o `deposito`. El depósito exige la CLABE registrada por la persona beneficiaria (HU-19); sin ella
responde 409. Con la solicitud suspendida, en posible incumplimiento o en baja el pago queda detenido (HU-25).
Nota (por confirmar con el área): en el backlog HU-24 es de la Fiduciaria del FIPASAHEM (SAH); aquí lo registra
Finanzas para poder cerrar el ciclo de CC, PS y RHF.
"""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios.apoyos.modelos import CalculoApoyo, Ministracion
from app.servicios.archivos.almacenamiento import guardar_pdf
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre.guardia import exigir_abierta
from app.servicios.contratos import clabe as cuentas
from app.servicios.contratos.modelos import Contrato
from app.servicios.cumplimiento.modelos import VerificacionCumplimiento
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.plazos import inhabiles, sumar_dias_habiles
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf
from app.servicios.solicitudes.resumen import dinero, folio_de, nombre_de, notificar_rol, obtener_solicitud

PLAZO_PAGO_DIAS_HABILES = 5
MEDIOS = ("cheque", "deposito")
ESTADOS_QUE_DETIENEN_EL_PAGO = ("suspendida", "posible_incumplimiento", "baja")
# Documentos del expediente que respaldan toda solicitud de pago (más la minuta en la última ministración).
SOPORTE = (("contrato_firmado", "Contrato firmado"), ("identificacion", "Identificación"),
           ("dictamen_tecnico", "Dictamen técnico"), ("dictamen_juridico", "Dictamen jurídico"))
SOPORTE_VERIFICACION = (("minuta_verificacion", "Minuta de la verificación"),)


def _ministracion(sesion: Session, ministracion_id: int) -> tuple[Ministracion, CalculoApoyo, Solicitud]:
    ministracion = sesion.get(Ministracion, ministracion_id)
    if ministracion is None:
        raise NoEncontrado("La ministración no existe.")
    calculo = sesion.get(CalculoApoyo, ministracion.calculo_id)
    return ministracion, calculo, obtener_solicitud(sesion, calculo.solicitud_id)


def _faltantes_de_soporte(sesion: Session, solicitud: Solicitud, ministracion: Ministracion) -> list[str]:
    expediente = exp.de_solicitud(sesion, solicitud)
    presentes = {d.tipo for d in expediente.documentos}
    requeridos = SOPORTE + (SOPORTE_VERIFICACION if ministracion.condicion == "verificacion" else ())
    return [etiqueta for tipo, etiqueta in requeridos if tipo not in presentes]


def solicitar(sesion: Session, ministracion_id: int, usuario: Usuario, hoy: date | None = None) -> SolicitudPago:
    ministracion, calculo, solicitud = _ministracion(sesion, ministracion_id)
    exigir_abierta(sesion, solicitud)
    if solicitud.estado in ESTADOS_QUE_DETIENEN_EL_PAGO:
        raise Conflicto(f"El pago está detenido: la solicitud está «{solicitud.estado.replace('_', ' ')}».")
    if sesion.scalar(select(SolicitudPago.id).where(SolicitudPago.ministracion_id == ministracion.id)):
        raise Conflicto("Esta ministración ya tiene solicitud de pago.")
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud.id))
    if contrato is None or contrato.estado != "firmado":
        raise Conflicto("No se puede solicitar el pago sin contrato firmado.")  # HU-23-CA-2
    if ministracion.condicion == "verificacion":
        verificacion = sesion.scalar(select(VerificacionCumplimiento).where(
            VerificacionCumplimiento.solicitud_id == solicitud.id, VerificacionCumplimiento.cumple.is_(True),
            VerificacionCumplimiento.pago_solicitado_en.is_not(None)))
        if verificacion is None or solicitud.estado != "verificada":
            raise Conflicto("Esta ministración exige una verificación en campo favorable.")
    elif solicitud.estado not in ("contratada", "verificada"):
        raise Conflicto(f"No se puede solicitar el pago de una solicitud «{solicitud.estado}».")
    faltantes = _faltantes_de_soporte(sesion, solicitud, ministracion)
    if faltantes:
        raise Conflicto("Falta soporte en el expediente: " + ", ".join(faltantes) + ".")
    hoy = hoy or fecha_hoy()
    limite = sumar_dias_habiles(hoy, PLAZO_PAGO_DIAS_HABILES, inhabiles(sesion))
    folio = folio_de(sesion, solicitud.id)
    lineas = ["PROBOSQUE - OFICIO DE SOLICITUD DE PAGO (documento de demostración)",
              f"Folio de la solicitud: {folio}", f"Programa: {solicitud.programa.nombre}",
              f"Persona beneficiaria: {nombre_de(solicitud)}",
              f"Ministración {ministracion.numero} ({ministracion.porcentaje}%): ${ministracion.monto:,.2f}",
              f"Monto total del apoyo: ${calculo.monto_total:,.2f}",
              f"Fecha límite de pago: {limite.strftime('%d/%m/%Y')}",
              "Soporte en el expediente: " + ", ".join(e for _, e in SOPORTE) +
              (", " + SOPORTE_VERIFICACION[0][1] if ministracion.condicion == "verificacion" else "") + "."]
    oficio = guardar_pdf(sesion, f"oficio-pago-{folio}-{ministracion.numero}.pdf", construir_pdf(lineas, [
        (" ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno])),
         "Solicita el pago")]))
    exp.agregar_documento(sesion, exp.de_solicitud(sesion, solicitud), oficio.id, "oficio_pago",
                          f"Oficio de solicitud de pago {ministracion.numero}")
    pago = SolicitudPago(ministracion_id=ministracion.id, solicitud_id=solicitud.id, fecha_limite_pago=limite,
                         solicitada_por_id=usuario.id, oficio_archivo_id=oficio.id,
                         soporte=", ".join(e for _, e in SOPORTE))
    sesion.add(pago)
    ministracion.estado = "solicitada"
    sesion.flush()
    notificar_rol(sesion, "finanzas", tipo="pago_solicitado", solicitud_id=solicitud.id,
                  asunto=f"Pago solicitado: {folio} (ministración {ministracion.numero})",
                  cuerpo=f"Folio {folio}: registre el pago de ${ministracion.monto:,.2f} antes del "
                         f"{limite.strftime('%d/%m/%Y')}.")
    registrar(sesion, accion="pago_solicitado", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              detalle=f"ministracion {ministracion.numero}", usuario_id=usuario.id)
    return pago


def vencer(sesion: Session, hoy: date | None = None) -> list[SolicitudPago]:
    """HU-24-CA-2: sin atender en 5 días hábiles, la solicitud queda `vencida`. Aún se puede pagar."""
    hoy = hoy or fecha_hoy()
    marcadas = []
    for pago in sesion.scalars(select(SolicitudPago).where(SolicitudPago.estado == "solicitada",
                                                           SolicitudPago.fecha_limite_pago < hoy)):
        pago.estado = "vencida"
        registrar(sesion, accion="solicitud_pago_vencida", recurso=f"solicitud:{pago.solicitud_id}",
                  resultado="exitoso")
        marcadas.append(pago)
    sesion.flush()
    return marcadas


def pagar(sesion: Session, solicitud_pago_id: int, usuario: Usuario, datos: dict,
          hoy: date | None = None) -> Pago:
    hoy = hoy or fecha_hoy()
    solicitud_pago = sesion.get(SolicitudPago, solicitud_pago_id)
    if solicitud_pago is None:
        raise NoEncontrado("La solicitud de pago no existe.")
    ministracion, calculo, solicitud = _ministracion(sesion, solicitud_pago.ministracion_id)
    exigir_abierta(sesion, solicitud)
    if solicitud_pago.estado not in ("solicitada", "vencida"):
        raise Conflicto("Esta solicitud de pago ya fue pagada o fue cancelada.")
    if solicitud.estado in ESTADOS_QUE_DETIENEN_EL_PAGO:
        raise Conflicto(f"El pago está detenido: la solicitud está «{solicitud.estado.replace('_', ' ')}».")
    errores = []
    medio = (datos.get("medio") or "").strip()
    if medio not in MEDIOS:
        errores.append({"campo": "medio", "mensaje": "El medio de pago debe ser «cheque» o «deposito»."})
    elif medio == "deposito" and cuentas.de_solicitud(sesion, solicitud.id) is None:
        raise Conflicto("No se puede pagar por depósito: la persona beneficiaria no ha registrado su CLABE.")
    fecha = datos.get("fecha")
    if fecha is None:
        errores.append({"campo": "fecha", "mensaje": "Captura la fecha del pago."})
    elif fecha > hoy:
        errores.append({"campo": "fecha", "mensaje": "La fecha del pago no puede ser futura."})
    try:
        monto = Decimal(str(datos.get("monto")))
    except Exception:
        monto = None
    if monto is None or monto != ministracion.monto:
        errores.append({"campo": "monto", "mensaje": f"El monto debe ser igual al de la ministración "
                                                     f"(${ministracion.monto:,.2f})."})
    if not (datos.get("referencia") or "").strip():
        errores.append({"campo": "referencia", "mensaje": "Captura la referencia (número de cheque o clave de rastreo)."})
    if errores:
        raise DatosInvalidos("El pago no es válido.", errores)
    retraso = solicitud_pago.estado == "vencida" or hoy > solicitud_pago.fecha_limite_pago
    pago = Pago(solicitud_pago_id=solicitud_pago.id, fecha=fecha, monto=monto, medio=medio,
                referencia=datos["referencia"].strip(), con_retraso=retraso, registrado_por_id=usuario.id,
                registrado_en=datetime.now(ZONA))
    sesion.add(pago)
    solicitud_pago.estado = "pagada"
    ministracion.estado = "pagada"
    sesion.flush()
    todas = list(sesion.scalars(select(Ministracion).where(Ministracion.calculo_id == calculo.id)))
    if all(m.estado == "pagada" for m in todas):
        solicitud.estado = "pagada"
    folio = folio_de(sesion, solicitud.id)
    correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="pago_registrado",
                  solicitud_id=solicitud.id, asunto=f"Se registró un pago de su solicitud {folio}",
                  cuerpo=f"Folio {folio}: se pagó la ministración {ministracion.numero} por ${monto:,.2f} "
                         f"({medio}, referencia {pago.referencia}).")
    registrar(sesion, accion="pago_registrado", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              detalle=f"ministracion {ministracion.numero}" + (" con retraso" if retraso else ""),
              usuario_id=usuario.id)
    sesion.flush()
    return pago


def motivo_no_elegible(sesion: Session, sp: SolicitudPago) -> str | None:
    """Por qué un pago no entra a la nómina (None si es elegible): completo, sin detener y con CLABE."""
    ministracion, _, solicitud = _ministracion(sesion, sp.ministracion_id)
    if solicitud.estado in ESTADOS_QUE_DETIENEN_EL_PAGO:
        return f"El pago está detenido: la solicitud está «{solicitud.estado.replace('_', ' ')}»."
    if cuentas.de_solicitud(sesion, solicitud.id) is None:
        return "La persona beneficiaria no ha registrado su CLABE."
    if _faltantes_de_soporte(sesion, solicitud, ministracion):
        return "Falta documentación de soporte en el expediente."
    return None


def nomina(sesion: Session) -> dict:
    """Pagos pendientes en orden de elegibilidad (la solicitud de pago más antigua primero, FIFO).
    `elegibles` entran al lote; `omitidas` quedan fuera con su motivo."""
    vencer(sesion)
    pendientes = list(sesion.scalars(select(SolicitudPago).where(SolicitudPago.estado.in_(("solicitada", "vencida")))
                                     .order_by(SolicitudPago.solicitada_en, SolicitudPago.id)))
    elegibles, omitidas = [], []
    for sp in pendientes:
        fila = _fila_solicitud_pago(sesion, sp)
        motivo = motivo_no_elegible(sesion, sp)
        (omitidas if motivo else elegibles).append({**fila, "motivo": motivo} if motivo else fila)
    total = sum((Decimal(f["monto"].replace("$", "").replace(",", "")) for f in elegibles), Decimal("0"))
    return {"elegibles": elegibles, "omitidas": omitidas, "total": dinero(total)}


def procesar_nomina(sesion: Session, usuario: Usuario, hoy: date | None = None) -> dict:
    """Paga por transferencia (CLABE registrada) todo lo elegible, en orden FIFO. La fecha la pone el sistema."""
    hoy = hoy or fecha_hoy()
    lote = f"NOM-{hoy:%Y%m%d}-{datetime.now(ZONA):%H%M%S}"
    pagados = []
    for n, fila in enumerate(nomina(sesion)["elegibles"], start=1):
        sp = sesion.get(SolicitudPago, fila["id"])
        ministracion = sesion.get(Ministracion, sp.ministracion_id)
        cuenta = cuentas.de_solicitud(sesion, sp.solicitud_id)
        pago = pagar(sesion, sp.id, usuario, {
            "fecha": hoy, "monto": str(ministracion.monto), "medio": "deposito",
            "referencia": f"{lote}-{n:03d}-{cuenta.clabe[-4:]}"}, hoy)
        pago.lote = lote
        pagados.append(fila["id"])
    registrar(sesion, accion="nomina_procesada", recurso=f"lote:{lote}", resultado="exitoso",
              detalle=f"{len(pagados)} pagos", usuario_id=usuario.id)
    sesion.flush()
    return {"lote": lote, "fecha": hoy, "pagados": pagados, **nomina(sesion)}


def _pdf_acuse_recepcion(sesion: Session, sp: SolicitudPago, pago: Pago, solicitud: Solicitud) -> bytes:
    ministracion, _, _ = _ministracion(sesion, sp.ministracion_id)
    confirmada = pago.recepcion_confirmada_en.astimezone(ZONA)
    nombre = nombre_de(solicitud)
    return construir_pdf([
        "PROBOSQUE - ACUSE DE RECEPCIÓN DEL PAGO (documento de demostración)",
        f"Folio de la solicitud: {folio_de(sesion, solicitud.id)}", f"Programa: {solicitud.programa.nombre}",
        f"Persona beneficiaria: {nombre}",
        f"Ministración {ministracion.numero} ({ministracion.porcentaje.normalize():f} %)",
        f"Monto recibido: {dinero(pago.monto)}", f"Medio de pago: {pago.medio}",
        f"Referencia: {pago.referencia}", f"Fecha del pago: {pago.fecha.strftime('%d/%m/%Y')}",
        f"Recepción confirmada el {confirmada:%d/%m/%Y a las %H:%M}.",
        f"La persona beneficiaria declara haber recibido el monto indicado."], [(nombre, "Recibí el pago")])


def acuse_recepcion_pdf(sesion: Session, solicitud_pago_id: int, usuario: Usuario) -> tuple[bytes, str]:
    """PDF del acuse de recepción del pago (solo de la persona beneficiaria, ya confirmado)."""
    sp = sesion.get(SolicitudPago, solicitud_pago_id)
    if sp is None:
        raise NoEncontrado("La solicitud de pago no existe.")
    solicitud = solicitudes.exigir_propietario(sesion, sp.solicitud_id, usuario)
    pago = sesion.scalar(select(Pago).where(Pago.solicitud_pago_id == sp.id))
    if pago is None or pago.recepcion_confirmada_en is None:
        raise Conflicto("Todavía no confirmas la recepción de este pago.")
    return (_pdf_acuse_recepcion(sesion, sp, pago, solicitud),
            f"acuse-pago-{folio_de(sesion, solicitud.id)}-{sp.id}.pdf")


def confirmar_recepcion(sesion: Session, solicitud_pago_id: int, usuario: Usuario) -> dict:
    """La persona beneficiaria confirma en el portal que recibió el dinero y obtiene su acuse."""
    sp = sesion.get(SolicitudPago, solicitud_pago_id)
    if sp is None:
        raise NoEncontrado("La solicitud de pago no existe.")
    solicitud = solicitudes.exigir_propietario(sesion, sp.solicitud_id, usuario)
    pago = sesion.scalar(select(Pago).where(Pago.solicitud_pago_id == sp.id))
    if pago is None:
        raise Conflicto("Este pago todavía no se registra.")
    if pago.recepcion_confirmada_en is None:
        pago.recepcion_confirmada_en = datetime.now(ZONA)
        registrar(sesion, accion="pago_recepcion_confirmada", recurso=f"solicitud:{solicitud.id}",
                  resultado="exitoso", usuario_id=usuario.id)
        sesion.flush()
        acuse = guardar_pdf(sesion, f"acuse-pago-{folio_de(sesion, solicitud.id)}-{sp.id}.pdf",
                            _pdf_acuse_recepcion(sesion, sp, pago, solicitud))
        exp.agregar_documento(sesion, exp.de_solicitud(sesion, solicitud), acuse.id, "acuse_pago",
                              f"Acuse de recepción del pago {sp.id}")
    return {"folio": folio_de(sesion, solicitud.id), "monto": dinero(pago.monto), "fecha_pago": pago.fecha,
            "referencia": pago.referencia, "medio": pago.medio,
            "recepcion_confirmada_en": pago.recepcion_confirmada_en,
            "texto": f"Acuse: la persona beneficiaria confirmó haber recibido {dinero(pago.monto)} "
                     f"el {pago.recepcion_confirmada_en.astimezone(ZONA):%d/%m/%Y a las %H:%M}."}


def _fila_solicitud_pago(sesion: Session, sp: SolicitudPago) -> dict:
    ministracion, calculo, solicitud = _ministracion(sesion, sp.ministracion_id)
    pago = sesion.scalar(select(Pago).where(Pago.solicitud_pago_id == sp.id))
    return {"id": sp.id, "ministracion_id": ministracion.id, "numero": ministracion.numero,
            "solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
            "programa": solicitud.programa.nombre, "nombre": nombre_de(solicitud),
            "monto": dinero(ministracion.monto), "porcentaje": f"{ministracion.porcentaje.normalize():f}",
            "condicion": ministracion.condicion, "estado": sp.estado,
            "solicitada_en": sp.solicitada_en, "fecha_limite_pago": sp.fecha_limite_pago,
            "tiene_oficio": bool(sp.oficio_archivo_id), "soporte": sp.soporte,
            "cuenta": cuentas.a_dict(cuentas.de_solicitud(sesion, solicitud.id)),
            "estado_solicitud": solicitud.estado,
            "pago": None if pago is None else {"fecha": pago.fecha, "monto": dinero(pago.monto),
                                               "medio": pago.medio, "referencia": pago.referencia,
                                               "con_retraso": pago.con_retraso, "lote": pago.lote,
                                               "recepcion_confirmada_en": pago.recepcion_confirmada_en}}


def bandeja(sesion: Session) -> dict:
    """`por_solicitar`: ministraciones programadas con su condición cumplida o no; `solicitudes`: las ya pedidas."""
    vencer(sesion)
    solicitudes = [_fila_solicitud_pago(sesion, sp) for sp in sesion.scalars(
        select(SolicitudPago).order_by(SolicitudPago.id.desc()))]
    por_solicitar = []
    for ministracion in sesion.scalars(select(Ministracion).where(Ministracion.estado == "programada")
                                       .order_by(Ministracion.id)):
        _, calculo, solicitud = _ministracion(sesion, ministracion.id)
        listo = (solicitud.estado == "verificada" if ministracion.condicion == "verificacion"
                 else solicitud.estado in ("contratada", "verificada"))
        por_solicitar.append({"ministracion_id": ministracion.id, "numero": ministracion.numero,
                              "solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
                              "programa": solicitud.programa.nombre, "nombre": nombre_de(solicitud),
                              "monto": dinero(ministracion.monto), "porcentaje": f"{ministracion.porcentaje.normalize():f}",
                              "condicion": ministracion.condicion,
                              "estado_solicitud": solicitud.estado, "lista": listo})
    return {"por_solicitar": por_solicitar, "solicitudes": solicitudes}


def oficio_archivo_id(sesion: Session, solicitud_pago_id: int) -> int:
    sp = sesion.get(SolicitudPago, solicitud_pago_id)
    if sp is None or not sp.oficio_archivo_id:
        raise NoEncontrado("La solicitud de pago no tiene oficio.")
    return sp.oficio_archivo_id


def detalle(sesion: Session, solicitud_pago_id: int) -> dict:
    sp = sesion.get(SolicitudPago, solicitud_pago_id)
    if sp is None:
        raise NoEncontrado("La solicitud de pago no existe.")
    return _fila_solicitud_pago(sesion, sp)
