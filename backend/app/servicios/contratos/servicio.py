"""HU-17 y HU-18: contrato, revisión de la Unidad Jurídica, firma autógrafa digitalizada y vencimiento.

Flujo: borrador → en_revision → (observado ↔ en_revision) → liberado → firma_cargada → firmado.
Si se agota el plazo de firma (10 días hábiles desde la liberación) el contrato pasa a `vencido` y la
solicitud a `baja`; la sustitución con la lista de espera es HU-35.
"""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios.apoyos import calculo
from app.servicios.archivos.almacenamiento import guardar_archivo, guardar_pdf
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre.guardia import exigir_abierta
from app.servicios.comite.modelos import ActaComite, AcuerdoComite
from app.servicios.contratos.modelos import Contrato
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.plazos import dias_habiles_restantes, inhabiles, sumar_dias_habiles
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf
from app.servicios.sustituciones.modelos import Sustitucion
from app.servicios.solicitudes.resumen import (
    dinero, exigir_region, folio_de, nombre_de, obtener_solicitud, sumar_meses,
)

PLAZO_FIRMA_DIAS_HABILES = 10  # D13
MESES_VIGENCIA = 6  # ficticio, por confirmar con el área
# Plantilla de cláusula por programa: texto ficticio y constante.
PLANTILLA = {
    "capturando_carbono": "El beneficiario se obliga a establecer y mantener la plantación para captura de "
                          "carbono en la superficie indicada y a entregar el informe final con evidencias.",
    "plantaciones_sustentables": "El beneficiario se obliga a establecer la plantación forestal comercial en "
                                 "la superficie indicada y a mantenerla durante la vigencia del contrato.",
    "restauracion_hidrologico_forestal": "El beneficiario se obliga a ejecutar las obras y prácticas de "
                                         "restauración hidrológico-forestal en la superficie indicada.",
}


def obtener(sesion: Session, contrato_id: int) -> Contrato:
    contrato = sesion.get(Contrato, contrato_id)
    if contrato is None:
        raise NoEncontrado("El contrato no existe.")
    return contrato


def de_solicitud(sesion: Session, solicitud_id: int) -> Contrato | None:
    return sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud_id))


def acuerdo_aprobado(sesion: Session, solicitud_id: int) -> AcuerdoComite | None:
    return sesion.scalar(select(AcuerdoComite).join(ActaComite, ActaComite.id == AcuerdoComite.acta_id).where(
        AcuerdoComite.solicitud_id == solicitud_id, AcuerdoComite.decision == "aprobada",
        ActaComite.estado == "emitida").order_by(AcuerdoComite.id.desc()))


def _exigir_estado(contrato: Contrato, *estados: str, accion: str) -> None:
    if contrato.estado not in estados:
        raise Conflicto(f"No se puede {accion}: el contrato está «{contrato.estado}».")


def crear(sesion: Session, solicitud_id: int, usuario: Usuario, actividades: str) -> Contrato:
    """HU-17-CA-1: con la solicitud aprobada, el contrato se llena con superficie, actividades y monto aprobado."""
    solicitud = obtener_solicitud(sesion, solicitud_id)
    exigir_abierta(sesion, solicitud)
    if solicitud.estado != "aprobada":
        raise Conflicto("Solo se elabora contrato para una solicitud aprobada por el comité.")
    if de_solicitud(sesion, solicitud_id) is not None:
        raise Conflicto("La solicitud ya tiene contrato.")
    # La sustituta (HU-35) sigue en `lista_espera` dentro del acta, que no se edita: su monto viene de la sustitución.
    sustitucion = sesion.scalar(select(Sustitucion).where(Sustitucion.sustituta_solicitud_id == solicitud_id))
    acuerdo = acuerdo_aprobado(sesion, solicitud_id)
    if sustitucion is not None:
        monto = sustitucion.monto_aprobado
    elif acuerdo is not None and acuerdo.monto_aprobado is not None:
        monto = acuerdo.monto_aprobado
    else:
        raise Conflicto("La solicitud no tiene un acuerdo de aprobación con monto.")
    superficie = calculo.superficie_apoyable(sesion, solicitud)
    contrato = Contrato(solicitud_id=solicitud_id, superficie_ha=superficie, monto_total=monto,
                        actividades=(actividades or "").strip(), elaborado_por_id=usuario.id)
    sesion.add(contrato)
    sesion.flush()
    registrar(sesion, accion="contrato_creado", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              usuario_id=usuario.id)
    return contrato


def editar(sesion: Session, contrato: Contrato, usuario: Usuario, actividades: str) -> Contrato:
    _exigir_estado(contrato, "borrador", "observado", accion="editar")
    exigir_abierta(sesion, obtener_solicitud(sesion, contrato.solicitud_id))
    contrato.actividades = (actividades or "").strip()
    sesion.flush()
    return contrato


def _pdf(sesion: Session, contrato: Contrato) -> bytes:
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    lineas = [
        "PROBOSQUE - CONTRATO DE APOYO (documento de demostración)",
        f"Folio de la solicitud: {folio_de(sesion, solicitud.id)}",
        f"Programa: {solicitud.programa.nombre}",
        f"Persona beneficiaria: {nombre_de(solicitud)}",
        f"Superficie apoyada: {contrato.superficie_ha:.4f} ha",
        f"Monto total del apoyo: ${contrato.monto_total:,.2f}",
        f"Actividades: {contrato.actividades}",
        PLANTILLA.get(solicitud.programa.clave, ""),
        f"Vigencia: {MESES_VIGENCIA} meses a partir de la firma.",
    ]
    if contrato.fecha_limite_firma:
        lineas.append(f"Fecha límite para firmar: {contrato.fecha_limite_firma.strftime('%d/%m/%Y')}")
    lineas.append("Firma de la persona beneficiaria: ______________________________")
    return construir_pdf(lineas)


def _regenerar_pdf(sesion: Session, contrato: Contrato) -> None:
    folio = folio_de(sesion, contrato.solicitud_id)
    archivo = guardar_pdf(sesion, f"contrato-{folio}.pdf", _pdf(sesion, contrato))
    contrato.archivo_id = archivo.id


def enviar(sesion: Session, contrato: Contrato, usuario: Usuario) -> Contrato:
    _exigir_estado(contrato, "borrador", "observado", accion="enviar a revisión")
    exigir_abierta(sesion, obtener_solicitud(sesion, contrato.solicitud_id))
    if not contrato.actividades:
        raise DatosInvalidos("Captura las actividades del contrato.",
                             [{"campo": "actividades", "mensaje": "Las actividades son obligatorias."}])
    contrato.estado = "en_revision"
    _regenerar_pdf(sesion, contrato)
    registrar(sesion, accion="contrato_en_revision", recurso=f"solicitud:{contrato.solicitud_id}",
              resultado="exitoso", usuario_id=usuario.id)
    return contrato


def observar(sesion: Session, contrato: Contrato, usuario: Usuario, observaciones: str) -> Contrato:
    """HU-17-CA-2: si Jurídica observa, regresa a ajuste y no se libera."""
    _exigir_estado(contrato, "en_revision", accion="observar")
    if not (observaciones or "").strip():
        raise DatosInvalidos("Las observaciones son obligatorias.",
                             [{"campo": "observaciones", "mensaje": "Escribe las observaciones del contrato."}])
    contrato.estado = "observado"
    contrato.observaciones_juridico = observaciones.strip()
    registrar(sesion, accion="contrato_observado", recurso=f"solicitud:{contrato.solicitud_id}",
              resultado="exitoso", detalle=contrato.observaciones_juridico[:200], usuario_id=usuario.id)
    sesion.flush()
    return contrato


def liberar(sesion: Session, contrato: Contrato, usuario: Usuario, hoy: date | None = None) -> Contrato:
    """Libera para firma: arranca el plazo de 10 días hábiles y se avisa a la persona beneficiaria."""
    _exigir_estado(contrato, "en_revision", accion="liberar")
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    hoy = hoy or fecha_hoy()
    contrato.estado = "liberado"
    contrato.observaciones_juridico = ""
    contrato.liberado_en = datetime.now(ZONA)
    contrato.fecha_limite_firma = sumar_dias_habiles(hoy, PLAZO_FIRMA_DIAS_HABILES, inhabiles(sesion))
    _regenerar_pdf(sesion, contrato)
    folio = folio_de(sesion, solicitud.id)
    correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="contrato_liberado",
                  solicitud_id=solicitud.id, asunto=f"Su contrato de la solicitud {folio} está listo para firma",
                  cuerpo=(f"Folio {folio}: descargue el contrato, fírmelo y súbalo en PDF antes del "
                          f"{contrato.fecha_limite_firma.strftime('%d/%m/%Y')} ({PLAZO_FIRMA_DIAS_HABILES} días "
                          "hábiles). Si no lo hace en ese plazo, se dará de baja su apoyo."))
    registrar(sesion, accion="contrato_liberado", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return contrato


def subir_firmado(sesion: Session, contrato: Contrato, usuario: Usuario, nombre: str, contenido: bytes,
                  hoy: date | None = None) -> Contrato:
    """Solo la dueña, con el contrato liberado y dentro del plazo (HU-18-CA-4)."""
    solicitud = solicitudes.exigir_propietario(sesion, contrato.solicitud_id, usuario)
    exigir_abierta(sesion, solicitud)
    _exigir_estado(contrato, "liberado", accion="subir el contrato firmado")
    if (hoy or fecha_hoy()) > contrato.fecha_limite_firma:
        raise Conflicto("El plazo para firmar el contrato ya venció.")
    archivo = guardar_pdf(sesion, nombre or "contrato-firmado.pdf", contenido)
    contrato.archivo_firmado_id = archivo.id
    contrato.motivo_rechazo_firma = ""
    contrato.estado = "firma_cargada"
    registrar(sesion, accion="contrato_firma_cargada", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return contrato


def validar_firma(sesion: Session, contrato: Contrato, usuario: Usuario, aceptar: bool, motivo: str = "",
                  hoy: date | None = None) -> Contrato:
    """La Delegación acepta (solicitud `contratada`) o rechaza con motivo (vuelve a `liberado`)."""
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    exigir_region(usuario, solicitud)
    exigir_abierta(sesion, solicitud)
    _exigir_estado(contrato, "firma_cargada", accion="validar la firma")
    folio = folio_de(sesion, solicitud.id)
    if aceptar:
        hoy = hoy or fecha_hoy()
        contrato.estado = "firmado"
        contrato.firmado_en = datetime.now(ZONA)
        contrato.fecha_fin = sumar_meses(hoy, MESES_VIGENCIA)
        contrato.motivo_rechazo_firma = ""
        solicitud.estado = "contratada"
        expediente = exp.de_solicitud(sesion, solicitud)
        exp.agregar_documento(sesion, expediente, contrato.archivo_firmado_id, "contrato_firmado",
                              "Contrato firmado")
        correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="contrato_firmado",
                      solicitud_id=solicitud.id, asunto=f"Su contrato de la solicitud {folio} quedó firmado",
                      cuerpo=f"Folio {folio}: la Delegación validó su contrato firmado. Vigencia hasta el "
                             f"{contrato.fecha_fin.strftime('%d/%m/%Y')}.")
        detalle = "firmado"
    else:
        if not (motivo or "").strip():
            raise DatosInvalidos("El motivo del rechazo es obligatorio.",
                                 [{"campo": "motivo", "mensaje": "Escribe por qué se rechaza el contrato firmado."}])
        contrato.estado = "liberado"
        contrato.motivo_rechazo_firma = motivo.strip()
        contrato.archivo_firmado_id = None
        correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="firma_rechazada",
                      solicitud_id=solicitud.id, asunto=f"Su contrato firmado de la solicitud {folio} fue rechazado",
                      cuerpo=f"Motivo: {contrato.motivo_rechazo_firma}. Suba el contrato firmado de nuevo antes del "
                             f"{contrato.fecha_limite_firma.strftime('%d/%m/%Y')}.")
        detalle = "rechazada"
    registrar(sesion, accion="contrato_firma_validada", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
              detalle=detalle, usuario_id=usuario.id)
    sesion.flush()
    return contrato


def vencer(sesion: Session, hoy: date | None = None, region_id: int | None = None) -> list[Solicitud]:
    """HU-18-CA-2: contratos liberados o con firma cargada y plazo vencido → `vencido`; solicitud → `baja`."""
    hoy = hoy or fecha_hoy()
    afectadas = []
    consulta = select(Contrato).where(Contrato.estado.in_(("liberado", "firma_cargada")),
                                      Contrato.fecha_limite_firma < hoy)
    for contrato in sesion.scalars(consulta):
        solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
        if region_id is not None and solicitud.region_id != region_id:
            continue
        contrato.estado = "vencido"
        solicitud.estado = "baja"
        folio = folio_de(sesion, solicitud.id)
        correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="contrato_vencido",
                      solicitud_id=solicitud.id, asunto=f"Su solicitud {folio} causó baja",
                      cuerpo=f"Folio {folio}: venció el plazo para firmar el contrato "
                             f"({contrato.fecha_limite_firma.strftime('%d/%m/%Y')}) y se dio de baja.")
        registrar(sesion, accion="contrato_vencido", recurso=f"solicitud:{solicitud.id}", resultado="exitoso",
                  detalle="baja")
        afectadas.append(solicitud)
    sesion.flush()
    return afectadas


def a_dict(sesion: Session, contrato: Contrato) -> dict:
    solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
    dias = None
    if contrato.estado == "liberado" and contrato.fecha_limite_firma:
        dias = dias_habiles_restantes(fecha_hoy(), contrato.fecha_limite_firma, inhabiles(sesion))
    return {
        "id": contrato.id, "solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
        "programa": solicitud.programa.nombre, "programa_clave": solicitud.programa.clave,
        "nombre": nombre_de(solicitud), "estado": contrato.estado, "tipo": contrato.tipo,
        "estado_solicitud": solicitud.estado, "delegacion": solicitud.region.nombre,
        "superficie_ha": str(contrato.superficie_ha), "monto_total": dinero(contrato.monto_total),
        "actividades": contrato.actividades, "observaciones_juridico": contrato.observaciones_juridico,
        "liberado_en": contrato.liberado_en, "fecha_limite_firma": contrato.fecha_limite_firma,
        "dias_habiles_restantes": dias, "firmado_en": contrato.firmado_en, "fecha_fin": contrato.fecha_fin,
        "motivo_rechazo_firma": contrato.motivo_rechazo_firma,
        "tiene_archivo": bool(contrato.archivo_id), "tiene_firmado": bool(contrato.archivo_firmado_id),
    }


def bandeja(sesion: Session, usuario: Usuario) -> dict:
    """Contratos y, para la Dirección, solicitudes aprobadas que todavía no tienen contrato."""
    filtro_region = usuario.region_id
    contratos = [c for c in sesion.scalars(select(Contrato).order_by(Contrato.id.desc()))
                 if filtro_region is None or obtener_solicitud(sesion, c.solicitud_id).region_id == filtro_region]
    con_contrato = {c.solicitud_id for c in contratos}
    pendientes = []
    for solicitud in sesion.scalars(select(Solicitud).where(Solicitud.estado == "aprobada").order_by(Solicitud.id)):
        if solicitud.id in con_contrato or (filtro_region is not None and solicitud.region_id != filtro_region):
            continue
        pendientes.append({"solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
                           "programa": solicitud.programa.nombre, "nombre": nombre_de(solicitud)})
    return {"contratos": [a_dict(sesion, c) for c in contratos], "sin_contrato": pendientes}
