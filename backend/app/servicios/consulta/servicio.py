"""HU-28: la persona solicitante consulta el resultado de su solicitud, escribiendo el folio.

Un folio ajeno responde igual que uno inexistente (HU-28-CA-2). Antes de publicar los resultados (HU-16) solo se
ven el estado y los hitos, sin puntaje ni posición. Después se ve el resultado con su motivo, el puntaje con su
desglose y los siguientes pasos (HU-28-CA-1), además del contrato, los pagos, la CLABE enmascarada y el cierre.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.excepciones import NoEncontrado
from app.servicios.apoyos import ministraciones as apoyos
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.cierre import padron
from app.servicios.cierre.modelos import CierreConvocatoria
from app.servicios.comite.modelos import ActaComite, AcuerdoComite
from app.servicios.contratos import clabe, servicio as contratos
from app.servicios.cumplimiento import servicio as cumplimiento
from app.servicios.incidencias import servicio as incidencias
from app.servicios.juridico.modelos import DictamenJuridico
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.priorizacion.modelos import Puntaje
from app.servicios.resultados.modelos import ResultadoPublicado
from app.servicios.seguimiento.modelos import DictamenTecnico
from app.servicios.solicitudes.modelos import Folio, Solicitud
from app.servicios.solicitudes.resumen import dinero, folio_de
from app.servicios.sustituciones import servicio as sustituciones

MENSAJE_NO_ENCONTRADO = "No se encontró una solicitud con ese folio."
ESTADO_TEXTO = {
    "enviada": "Enviada", "recibida": "Recibida", "con_faltantes": "Con documentos faltantes",
    "desechada": "Desechada", "no_procedente": "No procedente", "dictaminada": "Dictaminada",
    "factible": "Factible", "aprobada": "Aprobada", "lista_espera": "En lista de espera",
    "no_aprobada": "No aprobada", "contratada": "Contratada", "verificada": "Verificada",
    "posible_incumplimiento": "En revisión por posible incumplimiento", "suspendida": "Suspendida",
    "baja": "Baja", "pagada": "Pagada", "concluida": "Concluida",
}
# Resultados del comité: no se muestran hasta que se publiquen (HU-16).
RESULTADOS_DEL_COMITE = ("aprobada", "lista_espera", "no_aprobada")
ESTADO_ANTES_DE_PUBLICAR = "En evaluación del comité"
SIGUIENTE_ANTES_DE_PUBLICAR = "Espera la publicación de los resultados de la convocatoria."
RESULTADO_TEXTO = {"aprobada": "Aprobada", "lista_espera": "Lista de espera", "no_aprobada": "No aprobada",
                   "no_procedente": "No procedente"}


def _buscar(sesion: Session, usuario: Usuario, folio: str) -> Solicitud:
    valor = (folio or "").strip().upper()
    solicitud = None
    if valor:
        fila = sesion.scalar(select(Folio).where(Folio.valor == valor))
        solicitud = sesion.get(Solicitud, fila.solicitud_id) if fila is not None else None
    if solicitud is None or solicitud.solicitante_id != usuario.id:
        raise NoEncontrado(MENSAJE_NO_ENCONTRADO)
    return solicitud


def _publicado(sesion: Session, solicitud: Solicitud) -> bool:
    return solicitud.publicacion_id is not None and sesion.scalar(select(ResultadoPublicado.id).where(
        ResultadoPublicado.publicacion_id == solicitud.publicacion_id)) is not None


def _hitos(sesion: Session, solicitud: Solicitud) -> list[dict]:
    tecnico = sesion.scalar(select(DictamenTecnico).where(DictamenTecnico.solicitud_id == solicitud.id,
                                                          DictamenTecnico.estado == "emitido"))
    juridico = sesion.scalar(select(DictamenJuridico).where(DictamenJuridico.solicitud_id == solicitud.id,
                                                            DictamenJuridico.estado == "emitido",
                                                            DictamenJuridico.resultado == "procedente"))
    return [{"clave": "recibida", "texto": "Recibida", "alcanzado": solicitud.recibida_en is not None},
            {"clave": "dictaminada", "texto": "Dictaminada", "alcanzado": tecnico is not None
             and tecnico.resultado == "procede"},
            {"clave": "factible", "texto": "Factible", "alcanzado": juridico is not None}]


def _acuerdo(sesion: Session, solicitud_id: int) -> AcuerdoComite | None:
    return sesion.scalar(select(AcuerdoComite).join(ActaComite, ActaComite.id == AcuerdoComite.acta_id).where(
        AcuerdoComite.solicitud_id == solicitud_id, ActaComite.estado == "emitida").order_by(AcuerdoComite.id))


def _resultado(sesion: Session, solicitud: Solicitud) -> dict | None:
    """Lo que resolvió el comité (o los dictámenes) y su motivo, tal como se publicó."""
    acuerdo = _acuerdo(sesion, solicitud.id)
    if acuerdo is not None:
        return {"clave": acuerdo.decision, "texto": RESULTADO_TEXTO[acuerdo.decision], "motivo": acuerdo.motivo,
                "lugar_lista_espera": acuerdo.orden_lista_espera if acuerdo.decision == "lista_espera" else None}
    juridico = sesion.scalar(select(DictamenJuridico).where(DictamenJuridico.solicitud_id == solicitud.id,
                                                            DictamenJuridico.estado == "emitido",
                                                            DictamenJuridico.resultado == "no_procedente"))
    tecnico = sesion.scalar(select(DictamenTecnico).where(DictamenTecnico.solicitud_id == solicitud.id,
                                                          DictamenTecnico.estado == "emitido",
                                                          DictamenTecnico.resultado == "no_procede"))
    if solicitud.estado == "no_procedente":
        motivo = juridico.motivo if juridico is not None else (tecnico.fundamento if tecnico is not None else "")
        return {"clave": "no_procedente", "texto": RESULTADO_TEXTO["no_procedente"], "motivo": motivo,
                "lugar_lista_espera": None}
    return None


def _puntaje(sesion: Session, solicitud_id: int) -> dict | None:
    puntaje = sesion.scalar(select(Puntaje).where(Puntaje.solicitud_id == solicitud_id))
    return None if puntaje is None else {"total": puntaje.total, "desglose": puntaje.detalle}


def _pagos(sesion: Session, solicitud_id: int) -> list[dict]:
    filas = []
    calculo = apoyos.obtener(sesion, solicitud_id)
    for ministracion in (apoyos.ministraciones_de(sesion, calculo.id) if calculo is not None else []):
        sp = sesion.scalar(select(SolicitudPago).where(SolicitudPago.ministracion_id == ministracion.id))
        pago = sesion.scalar(select(Pago).where(Pago.solicitud_pago_id == sp.id)) if sp is not None else None
        filas.append({"numero": ministracion.numero, "monto": dinero(ministracion.monto),
                      "condicion": apoyos.ETIQUETA_CONDICION[ministracion.condicion],
                      "estado": ministracion.estado,
                      "pago": None if pago is None else {"solicitud_pago_id": sp.id, "recepcion_confirmada_en": pago.recepcion_confirmada_en,
                                                         "fecha": pago.fecha, "medio": pago.medio,
                                                         "referencia": pago.referencia}})
    return filas


def _siguiente_paso(sesion: Session, solicitud: Solicitud, resultado: dict | None, contrato) -> str:
    estado = solicitud.estado
    if estado == "lista_espera":
        lugar = resultado["lugar_lista_espera"] if resultado else None
        return f"Espera un lugar: eres la número {lugar} de la lista de espera." if lugar \
            else "Espera un lugar en la lista de espera."
    if estado == "no_aprobada":
        return "Tu solicitud no fue aprobada. No hay más pasos."
    if estado == "aprobada":
        if contrato is None or contrato.estado in ("borrador", "en_revision", "observado"):
            return "Espera la elaboración y revisión de tu contrato."
        if contrato.estado == "liberado":
            return (f"Firma tu contrato y súbelo en PDF antes del "
                    f"{contrato.fecha_limite_firma.strftime('%d/%m/%Y')}.")
        return "Tu contrato firmado está en validación por la Delegación."
    if estado == "contratada":
        if clabe.de_solicitud(sesion, solicitud.id) is None:
            return "Registra tu CLABE para poder recibir el apoyo por depósito."
        if solicitud.programa.clave == "capturando_carbono" and cumplimiento.informe_de(sesion, solicitud.id) is None:
            return "Entrega tu informe final con evidencias."
        return "Espera la verificación en campo y, en su caso, el pago de tus ministraciones."
    if estado == "verificada":
        return "Tu verificación fue favorable: espera el pago de tu última ministración."
    if estado == "pagada":
        return "Ya recibiste todos tus pagos: espera el cierre del ejercicio de la convocatoria."
    if estado == "concluida":
        return "Tu apoyo concluyó. No hay más pasos."
    if estado == "posible_incumplimiento":
        return "La Unidad Jurídica revisa tu caso: tus pagos están detenidos mientras tanto."
    if estado == "suspendida":
        return "Tu apoyo está suspendido: comunícate con la Unidad Jurídica."
    if estado == "baja":
        return "Tu solicitud causó baja. No hay más pasos."
    if estado == "con_faltantes":
        return "Entrega los documentos faltantes en el plazo indicado."
    if estado in ("desechada", "no_procedente"):
        return "Tu solicitud no continuó. No hay más pasos."
    return "Espera la revisión de tu solicitud."


def consultar(sesion: Session, usuario: Usuario, folio: str) -> dict:
    """HU-28. Con MI_RESULTADO_DETALLE_VISIBLE=false (profesor) no salen el siguiente paso, el resultado de la
    convocatoria, el puntaje ni el avance."""
    salida = _consultar(sesion, usuario, folio)
    if not obtener_configuracion().mi_resultado_detalle_visible:
        salida.update(siguiente_paso="", hitos=[], resultado=None, puntaje=None, detalle_visible=False)
    else:
        salida["detalle_visible"] = True
    return salida


def _consultar(sesion: Session, usuario: Usuario, folio: str) -> dict:
    solicitud = _buscar(sesion, usuario, folio)
    publicado = _publicado(sesion, solicitud)
    estado = solicitud.estado
    salida = {"folio": folio_de(sesion, solicitud.id), "solicitud_id": solicitud.id,
              "beneficiaria": padron.es_beneficiaria(sesion, solicitud.id),
              "programa": solicitud.programa.nombre, "resultados_publicados": publicado,
              "hitos": _hitos(sesion, solicitud)}
    if not publicado and estado in RESULTADOS_DEL_COMITE:
        return {**salida, "estado": estado, "estado_texto": ESTADO_ANTES_DE_PUBLICAR,
                "siguiente_paso": SIGUIENTE_ANTES_DE_PUBLICAR}
    contrato = contratos.de_solicitud(sesion, solicitud.id)
    resultado = _resultado(sesion, solicitud)
    salida.update(estado=estado, estado_texto=ESTADO_TEXTO.get(estado, estado),
                  siguiente_paso=_siguiente_paso(sesion, solicitud, resultado, contrato))
    if not publicado:
        return salida
    sustituta = sustituciones.de_sustituta(sesion, solicitud.id)
    baja = sustituciones.de_baja(sesion, solicitud.id)
    cierre = sesion.scalar(select(CierreConvocatoria).where(CierreConvocatoria.publicacion_id == solicitud.publicacion_id))
    cuenta = clabe.a_dict(clabe.de_solicitud(sesion, solicitud.id))
    salida.update(
        resultado=resultado, puntaje=_puntaje(sesion, solicitud.id),
        contrato=None if contrato is None or contrato.estado in ("borrador", "en_revision", "observado") else {
            "estado": contrato.estado, "monto_total": dinero(contrato.monto_total),
            "fecha_limite_firma": contrato.fecha_limite_firma, "fecha_fin": contrato.fecha_fin},
        pagos=_pagos(sesion, solicitud.id), cuenta=cuenta,
        sustitucion=("Tu solicitud pasó de la lista de espera a aprobada por la sustitución de una baja."
                     if sustituta is not None else
                     "Tu lugar en la convocatoria se asignó a otra persona de la lista de espera."
                     if baja is not None else None),
        cierre=None if cierre is None else {"cerrada_en": cierre.cerrado_en},
        reintegro=incidencias.reintegro(sesion, solicitud.id))
    return salida
