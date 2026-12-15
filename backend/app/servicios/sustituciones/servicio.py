"""HU-35: sustitución de una baja con la lista de espera (Dirección).

Toma una candidata de la lista de espera, por defecto la **primera** (por `orden_lista_espera`) cuyo monto quepa en
el presupuesto libre de la convocatoria (que ya incluye el recurso liberado por la baja). Se puede elegir otra que
quepa, pero entonces hace falta motivo, como en el comité (HU-15-CA-3). La acta del comité y los resultados ya
publicados NO se editan (HU-16-CA-5): la sustitución se guarda aparte y el contrato de la sustituta toma de ahí su
monto. La sustituta pasa a `aprobada` y entra al flujo de contrato (HU-17).
"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre.guardia import exigir_abierta
from app.servicios.comite.modelos import ActaComite, AcuerdoComite
from app.servicios.contratos import servicio as contratos
from app.servicios.contratos.modelos import Contrato
from app.servicios.incidencias.modelos import Incidencia
from app.servicios.incidencias.servicio import CAUSAS
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.priorizacion.modelos import Priorizacion, PriorizacionItem
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.seguimiento import correo
from app.servicios.seguimiento import expediente as exp
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.resumen import dinero, folio_de, nombre_de, notificar_rol, obtener_solicitud
from app.servicios.sustituciones.modelos import Sustitucion

# Estados que mantienen comprometido el recurso de una persona beneficiaria.
COMPROMETEN = ("aprobada", "contratada", "verificada", "posible_incumplimiento", "suspendida", "pagada",
               "concluida")


def de_baja(sesion: Session, baja_id: int) -> Sustitucion | None:
    """Primera sustitución de la baja (para saber si ya se le reasignó algo)."""
    return sesion.scalar(select(Sustitucion).where(Sustitucion.baja_solicitud_id == baja_id).order_by(Sustitucion.id))


def de_baja_todas(sesion: Session, baja_id: int) -> list[Sustitucion]:
    """Una baja libera dinero, no un cupo: puede sustituirse con varias candidatas mientras alcance el presupuesto."""
    return list(sesion.scalars(select(Sustitucion).where(Sustitucion.baja_solicitud_id == baja_id)
                               .order_by(Sustitucion.id)))


def de_sustituta(sesion: Session, solicitud_id: int) -> Sustitucion | None:
    return sesion.scalar(select(Sustitucion).where(Sustitucion.sustituta_solicitud_id == solicitud_id))


def _publicacion(sesion: Session, solicitud: Solicitud) -> Publicacion:
    publicacion = sesion.get(Publicacion, solicitud.publicacion_id) if solicitud.publicacion_id else None
    if publicacion is None or publicacion.presupuesto_total is None:
        raise Conflicto("La convocatoria de la solicitud no tiene presupuesto.")
    return publicacion


def monto_comprometido(sesion: Session, solicitud: Solicitud) -> Decimal:
    """Monto con el que la solicitud ocupa presupuesto: el de la sustitución, o el del acuerdo de aprobación."""
    sustitucion = de_sustituta(sesion, solicitud.id)
    if sustitucion is not None:
        return Decimal(sustitucion.monto_aprobado)
    acuerdo = contratos.acuerdo_aprobado(sesion, solicitud.id)
    return Decimal(acuerdo.monto_aprobado) if acuerdo is not None and acuerdo.monto_aprobado is not None \
        else Decimal(0)


def presupuesto_libre(sesion: Session, publicacion: Publicacion) -> Decimal:
    solicitudes = sesion.scalars(select(Solicitud).where(Solicitud.publicacion_id == publicacion.id,
                                                         Solicitud.estado.in_(COMPROMETEN)))
    # Si el comité autorizó un monto distinto para el corte, ese es el dinero disponible (2026-12-13).
    priorizacion = sesion.scalar(select(Priorizacion).where(Priorizacion.publicacion_id == publicacion.id))
    total = Decimal(priorizacion.monto_autorizado) if priorizacion is not None and \
        priorizacion.monto_autorizado is not None else Decimal(publicacion.presupuesto_total)
    return total - sum((monto_comprometido(sesion, s) for s in solicitudes), Decimal(0))


def monto_liberado(sesion: Session, baja: Solicitud) -> Decimal:
    """Lo aprobado menos lo ya pagado (lo pagado es un reintegro, que atiende HU-34 y no esta historia)."""
    contrato = contratos.de_solicitud(sesion, baja.id)
    base = Decimal(contrato.monto_total) if contrato is not None else monto_comprometido(sesion, baja)
    pagado = sesion.scalar(select(func.coalesce(func.sum(Pago.monto), 0)).join(
        SolicitudPago, SolicitudPago.id == Pago.solicitud_pago_id).where(SolicitudPago.solicitud_id == baja.id))
    return max(base - Decimal(pagado), Decimal(0))


def motivo_de_baja(sesion: Session, baja: Solicitud) -> str:
    incidencia = sesion.scalar(select(Incidencia).where(Incidencia.solicitud_id == baja.id,
                                                        Incidencia.accion == "baja").order_by(Incidencia.id.desc()))
    if incidencia is not None:
        return f"{CAUSAS.get(incidencia.causa, incidencia.causa)}: {incidencia.descripcion}"
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == baja.id))
    if contrato is not None and contrato.estado == "vencido":
        return "No firmó el contrato dentro del plazo."
    return "Baja de la solicitud."


def _orden_lista_espera(sesion: Session, solicitud_id: int) -> int:
    acuerdo = sesion.scalar(select(AcuerdoComite).join(ActaComite, ActaComite.id == AcuerdoComite.acta_id).where(
        AcuerdoComite.solicitud_id == solicitud_id, AcuerdoComite.decision == "lista_espera",
        ActaComite.estado == "emitida").order_by(AcuerdoComite.id.desc()))
    return acuerdo.orden_lista_espera if acuerdo is not None and acuerdo.orden_lista_espera else 10 ** 6


def candidatas(sesion: Session, publicacion: Publicacion, libre: Decimal) -> list[dict]:
    """Lista de espera vigente, en su orden, con el monto de la propuesta y si cabe en el presupuesto libre."""
    items = {i.solicitud_id: i for i in sesion.scalars(select(PriorizacionItem).join(
        Priorizacion, Priorizacion.id == PriorizacionItem.priorizacion_id).where(
        Priorizacion.publicacion_id == publicacion.id))}
    filas = []
    for solicitud in sesion.scalars(select(Solicitud).where(Solicitud.publicacion_id == publicacion.id,
                                                            Solicitud.estado == "lista_espera")):
        item = items.get(solicitud.id)
        monto = Decimal(item.monto) if item is not None else Decimal(solicitud.monto_solicitado or 0)
        filas.append({"solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
                      "nombre": nombre_de(solicitud), "orden": _orden_lista_espera(sesion, solicitud.id),
                      "puntaje": item.puntaje if item is not None else None, "monto": monto,
                      "cabe": monto > 0 and monto <= libre})
    return sorted(filas, key=lambda f: (f["orden"], f["solicitud_id"]))


def _salida_candidata(c: dict) -> dict:
    return {**c, "monto": dinero(c["monto"])}


def contexto(sesion: Session, baja_id: int) -> dict:
    baja = obtener_solicitud(sesion, baja_id)
    if baja.estado != "baja":
        raise Conflicto("Solo se sustituye una solicitud en baja.")
    publicacion = _publicacion(sesion, baja)
    libre = presupuesto_libre(sesion, publicacion)
    lista = candidatas(sesion, publicacion, libre)
    hechas = [_sustitucion_dict(sesion, s) for s in de_baja_todas(sesion, baja_id)]
    primera = next((c for c in lista if c["cabe"]), None)
    return {"baja": {"solicitud_id": baja.id, "folio": folio_de(sesion, baja.id), "programa": baja.programa.nombre,
                     "nombre": nombre_de(baja), "motivo": motivo_de_baja(sesion, baja),
                     "monto_liberado": dinero(monto_liberado(sesion, baja)), "estado": "Baja registrada"},
            "convocatoria": {"id": publicacion.id, "titulo": publicacion.titulo,
                             "presupuesto_libre": dinero(libre)},
            "candidatas": [_salida_candidata(c) for c in lista],
            "sugerida_id": primera["solicitud_id"] if primera else None,
            "sustituciones": hechas, "sustitucion": hechas[-1] if hechas else None}


def _sustitucion_dict(sesion: Session, s: Sustitucion) -> dict:
    return {"baja_solicitud_id": s.baja_solicitud_id, "baja_folio": folio_de(sesion, s.baja_solicitud_id),
            "sustituta_solicitud_id": s.sustituta_solicitud_id,
            "sustituta_folio": folio_de(sesion, s.sustituta_solicitud_id),
            "monto_liberado": dinero(s.monto_liberado), "monto_aprobado": dinero(s.monto_aprobado),
            "motivo": s.motivo, "omitidas": s.omitidas, "aplicada_en": s.aplicada_en}


def aplicar(sesion: Session, baja_id: int, usuario: Usuario, candidata_id: int | None = None,
            motivo: str = "") -> Sustitucion:
    baja = obtener_solicitud(sesion, baja_id)
    exigir_abierta(sesion, baja)
    if baja.estado != "baja":
        raise Conflicto("Solo se sustituye una solicitud en baja.")
    publicacion = _publicacion(sesion, baja)
    libre = presupuesto_libre(sesion, publicacion)
    lista = candidatas(sesion, publicacion, libre)
    if not lista:
        raise Conflicto("No hay candidatos en la lista de espera.")  # HU-35-CA-2
    viables = [c for c in lista if c["cabe"]]
    if not viables:
        raise Conflicto("Ningún candidato de la lista de espera cabe en el presupuesto liberado.")
    # El sistema no escoge a quien reemplaza: lo decide el Comité y se registra aquí (2026-12-13).
    if candidata_id is None:
        raise DatosInvalidos("Elige a la persona que el Comité decidió incorporar.",
                             [{"campo": "candidata_id", "mensaje": "Elige a la candidata de la lista de espera."}])
    elegida = viables[0]
    if candidata_id is not None:
        elegida = next((c for c in lista if c["solicitud_id"] == candidata_id), None)
        if elegida is None:
            raise Conflicto("La candidata no está en la lista de espera de la convocatoria.")
        if not elegida["cabe"]:
            raise Conflicto("El monto de la candidata no cabe en el presupuesto liberado.")
    if not (motivo or "").strip():
        raise DatosInvalidos("Registra la decisión del Comité.",
                             [{"campo": "motivo", "mensaje": "Escribe la decisión o el acuerdo del Comité."}])
    motivo = (motivo or "").strip()
    omitidas = [{"folio": c["folio"], "orden": c["orden"],
                 "motivo": "No cabe en el presupuesto liberado" if not c["cabe"] else "No elegida"}
                for c in lista if c["orden"] < elegida["orden"]]
    sustituta = obtener_solicitud(sesion, elegida["solicitud_id"])
    exigir_abierta(sesion, sustituta)
    folio_baja = folio_de(sesion, baja_id)
    sustitucion = Sustitucion(baja_solicitud_id=baja_id, sustituta_solicitud_id=sustituta.id,
                              monto_liberado=monto_liberado(sesion, baja), monto_aprobado=elegida["monto"],
                              motivo=motivo or f"Sustitución de {folio_baja}", omitidas=omitidas,
                              aplicada_por_id=usuario.id, aplicada_en=datetime.now(ZONA))
    sesion.add(sustitucion)
    sustituta.estado = "aprobada"
    folio = folio_de(sesion, sustituta.id)
    correo.enviar(sesion, destinatario=sustituta.solicitante.correo, tipo="sustitucion", solicitud_id=sustituta.id,
                  asunto=f"Su solicitud {folio} fue aprobada",
                  cuerpo=f"Folio {folio}: se liberó un lugar en la convocatoria y su solicitud pasó de la lista de "
                         "espera a aprobada. Pronto se elaborará su contrato.")
    notificar_rol(sesion, "direccion_restauracion", tipo="sustitucion", solicitud_id=sustituta.id,
                  asunto=f"Sustitución aplicada: {folio}",
                  cuerpo=f"Folio {folio}: sustituye a {folio_baja}; ya se puede elaborar su contrato.")
    registrar(sesion, accion="sustitucion_aplicada", recurso=f"solicitud:{baja_id}", resultado="exitoso",
              detalle=f"sustituta {folio}", usuario_id=usuario.id)
    quien = " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))
    lineas = [f"Sale: folio {folio_baja}. Entra: folio {folio}.", f"Monto aprobado: ${elegida['monto']}.",
              f"Decisión del Comité: {motivo}"]
    for caso, tipo in ((baja, "sustitucion"), (sustituta, "sustituta")):
        exp.minuta_de_paso(sesion, exp.de_solicitud(sesion, caso), "Sustitución", tipo, lineas, quien)
    sesion.flush()
    return sustitucion


def bandeja(sesion: Session) -> dict:
    """Bajas por sustituir (con cuántas candidatas hay) y sustituciones ya aplicadas."""
    pendientes, aplicadas = [], []
    for baja in sesion.scalars(select(Solicitud).where(Solicitud.estado == "baja").order_by(Solicitud.id)):
        hechas = de_baja_todas(sesion, baja.id)
        aplicadas.extend(_sustitucion_dict(sesion, s) for s in hechas)
        try:
            libre = presupuesto_libre(sesion, _publicacion(sesion, baja))
            lista = candidatas(sesion, _publicacion(sesion, baja), libre)
        except Conflicto:
            lista = []
        # Sigue pendiente mientras el dinero libre alcance para otra candidata.
        if hechas and not any(c["cabe"] for c in lista):
            continue
        pendientes.append({"solicitud_id": baja.id, "folio": folio_de(sesion, baja.id),
                           "programa": baja.programa.nombre, "nombre": nombre_de(baja),
                           "motivo": motivo_de_baja(sesion, baja), "monto_liberado": dinero(monto_liberado(sesion, baja)),
                           "candidatas": len(lista), "con_cabida": sum(1 for c in lista if c["cabe"])})
    return {"pendientes": pendientes, "aplicadas": aplicadas}
