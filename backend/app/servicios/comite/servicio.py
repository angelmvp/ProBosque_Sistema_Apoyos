"""HU-15: sesión del comité. Acuerdos por solicitud, asistencia y votos de los integrantes, y acta.

Los integrantes son registros de demostración FICTICIOS. En la operación real votan personas reales del
Comité de Admisión y Seguimiento (R10); aquí la Secretaría Técnica (`direccion.general`) captura sus votos.
"""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios.archivos.almacenamiento import guardar_archivo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.comite.modelos import ActaComite, AcuerdoComite, IntegranteComite, VotoComite
from app.servicios.juridico.modelos import DictamenJuridico
from app.servicios.priorizacion import servicio as priorizaciones
from app.servicios.priorizacion.modelos import Priorizacion, PriorizacionItem
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.modelos import DictamenTecnico
from app.servicios.solicitudes import folios
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

DECISIONES = ("aprobada", "lista_espera", "no_aprobada")
VOTOS = ("a_favor", "en_contra", "abstencion")
ETIQUETA_DECISION = {"aprobada": "Aprobada", "lista_espera": "Lista de espera", "no_aprobada": "No aprobada"}
NOTA_INTEGRANTES = ("Los integrantes del comité son registros de demostración ficticios; en la operación "
                    "real votan las personas del Comité de Admisión y Seguimiento.")
# Decisión equivalente a lo propuesto por la priorización.
_EQUIVALENTE = {"asignada": "aprobada", "lista_espera": "lista_espera"}


def _priorizacion(sesion: Session, publicacion_id: int) -> Priorizacion:
    priorizaciones.convocatoria(sesion, publicacion_id)
    priorizacion = priorizaciones.obtener(sesion, publicacion_id)
    if priorizacion is None or priorizacion.estado == "propuesta":
        raise Conflicto("La propuesta de esta convocatoria todavía no se envió al comité.")
    return priorizacion


def obtener_acta(sesion: Session, priorizacion: Priorizacion) -> ActaComite | None:
    return sesion.scalar(select(ActaComite).where(ActaComite.priorizacion_id == priorizacion.id))


def _acta_editable(sesion: Session, priorizacion: Priorizacion) -> ActaComite:
    """Acta en borrador (se crea en la primera captura). La emitida no se modifica (409)."""
    acta = obtener_acta(sesion, priorizacion)
    if acta is not None and acta.estado == "emitida":
        raise Conflicto("El acta ya fue emitida y no se puede modificar.")
    if acta is None:
        acta = ActaComite(priorizacion_id=priorizacion.id)
        sesion.add(acta)
        sesion.flush()
    return acta


def integrantes_activos(sesion: Session) -> list[IntegranteComite]:
    return list(sesion.scalars(select(IntegranteComite).where(IntegranteComite.activo.is_(True))
                               .order_by(IntegranteComite.id)))


def quorum_requerido(activos: int) -> int:
    """Hay quórum cuando los presentes son más de la mitad de los integrantes activos."""
    return activos // 2 + 1


def _items(sesion: Session, priorizacion: Priorizacion) -> list[PriorizacionItem]:
    return priorizaciones.items(sesion, priorizacion)


def _cambia(item: PriorizacionItem, decision: str) -> bool:
    return _EQUIVALENTE[item.resultado_propuesto] != decision


def guardar_acuerdos(sesion: Session, publicacion_id: int, usuario: Usuario, datos: dict) -> ActaComite:
    """Un acuerdo por solicitud de la propuesta. Lo no capturado se mantiene como se propuso.
    Todo cambio frente a la propuesta exige motivo (HU-15-CA-3)."""
    priorizacion = _priorizacion(sesion, publicacion_id)
    if priorizacion.estado == "cerrada":
        raise Conflicto("El acta ya fue emitida y no se puede modificar.")
    acta = _acta_editable(sesion, priorizacion)
    items = {i.solicitud_id: i for i in _items(sesion, priorizacion)}
    recibidos = {}
    errores = []
    for indice, acuerdo in enumerate(datos.get("acuerdos") or []):
        campo = f"acuerdos[{indice}]"
        solicitud_id = acuerdo.get("solicitud_id")
        decision = (acuerdo.get("decision") or "").strip()
        if solicitud_id not in items:
            errores.append({"campo": f"{campo}.solicitud_id",
                            "mensaje": "La solicitud no está en la propuesta enviada al comité."})
        elif decision not in DECISIONES:
            errores.append({"campo": f"{campo}.decision",
                            "mensaje": "La decisión debe ser «aprobada», «lista_espera» o «no_aprobada»."})
        elif _cambia(items[solicitud_id], decision) and not (acuerdo.get("motivo") or "").strip():
            errores.append({"campo": f"{campo}.motivo",
                            "mensaje": "Todo cambio frente a la propuesta exige motivo."})
        else:
            recibidos[solicitud_id] = (decision, (acuerdo.get("motivo") or "").strip())
    if "fecha_sesion" in datos and datos["fecha_sesion"] is not None:
        if datos["fecha_sesion"] > fecha_hoy():
            errores.append({"campo": "fecha_sesion", "mensaje": "La fecha de la sesión no puede ser futura."})
        else:
            acta.fecha_sesion = datos["fecha_sesion"]
    if errores:
        raise DatosInvalidos("Los acuerdos no son válidos.", errores)
    actuales = {a.solicitud_id: a for a in sesion.scalars(select(AcuerdoComite).where(
        AcuerdoComite.acta_id == acta.id))}
    for solicitud_id, item in items.items():
        decision, motivo = recibidos.get(solicitud_id) or (
            (actuales[solicitud_id].decision, actuales[solicitud_id].motivo) if solicitud_id in actuales
            else (_EQUIVALENTE[item.resultado_propuesto], ""))
        acuerdo = actuales.get(solicitud_id)
        if acuerdo is None:
            acuerdo = AcuerdoComite(acta_id=acta.id, solicitud_id=solicitud_id, decision=decision)
            sesion.add(acuerdo)
        acuerdo.decision, acuerdo.motivo = decision, motivo
        acuerdo.modifica_propuesta = _cambia(item, decision)
    sesion.flush()
    return acta


def guardar_votos(sesion: Session, publicacion_id: int, usuario: Usuario, votos: list[dict]) -> ActaComite:
    priorizacion = _priorizacion(sesion, publicacion_id)
    if priorizacion.estado == "cerrada":
        raise Conflicto("El acta ya fue emitida y no se puede modificar.")
    acta = _acta_editable(sesion, priorizacion)
    activos = {i.id: i for i in integrantes_activos(sesion)}
    errores = []
    for indice, v in enumerate(votos):
        campo = f"votos[{indice}]"
        if v.get("integrante_id") not in activos:
            errores.append({"campo": f"{campo}.integrante_id", "mensaje": "El integrante no existe o no está activo."})
        elif v.get("presente") and v.get("voto") not in VOTOS:
            errores.append({"campo": f"{campo}.voto",
                            "mensaje": "Quien está presente debe votar «a_favor», «en_contra» o «abstencion»."})
        elif not v.get("presente") and v.get("voto"):
            errores.append({"campo": f"{campo}.voto", "mensaje": "Quien no estuvo presente no vota."})
    if errores:
        raise DatosInvalidos("Los votos no son válidos.", errores)
    existentes = {v.integrante_id: v for v in sesion.scalars(select(VotoComite).where(VotoComite.acta_id == acta.id))}
    for v in votos:
        registro = existentes.get(v["integrante_id"])
        if registro is None:
            registro = VotoComite(acta_id=acta.id, integrante_id=v["integrante_id"])
            sesion.add(registro)
        registro.presente = bool(v["presente"])
        registro.voto = v["voto"] if v["presente"] else None
    acta.quorum_requerido = quorum_requerido(len(activos))
    sesion.flush()
    return acta


def _conteo_votos(sesion: Session, acta: ActaComite | None) -> dict:
    cuenta = {"presentes": 0, "a_favor": 0, "en_contra": 0, "abstencion": 0}
    if acta is not None:
        for v in sesion.scalars(select(VotoComite).where(VotoComite.acta_id == acta.id)):
            if v.presente:
                cuenta["presentes"] += 1
                if v.voto in VOTOS:
                    cuenta[v.voto] += 1
    return cuenta


def _acuerdos_efectivos(sesion: Session, priorizacion: Priorizacion, acta: ActaComite | None) -> list[dict]:
    guardados = {a.solicitud_id: a for a in sesion.scalars(select(AcuerdoComite).where(
        AcuerdoComite.acta_id == acta.id))} if acta is not None else {}
    filas = []
    for item in _items(sesion, priorizacion):
        solicitud = sesion.get(Solicitud, item.solicitud_id)
        acuerdo = guardados.get(item.solicitud_id)
        decision = acuerdo.decision if acuerdo else _EQUIVALENTE[item.resultado_propuesto]
        juridico = sesion.scalar(select(DictamenJuridico).where(DictamenJuridico.solicitud_id == item.solicitud_id))
        folio = folios.folio_de(sesion, item.solicitud_id)
        tecnico = sesion.scalar(select(DictamenTecnico).where(DictamenTecnico.solicitud_id == item.solicitud_id))
        filas.append({
            "solicitud_id": item.solicitud_id, "posicion": item.posicion, "folio": folio.valor if folio else None,
            "nombre": priorizaciones._nombre(solicitud), "puntaje": item.puntaje,
            "monto": priorizaciones.dinero(item.monto),
            "propuesta": {"resultado": item.resultado_propuesto, "motivo": item.motivo,
                          "orden_lista_espera": item.orden_lista_espera},
            "decision": decision, "motivo": acuerdo.motivo if acuerdo else "",
            "modifica_propuesta": bool(acuerdo and acuerdo.modifica_propuesta),
            "orden_lista_espera": acuerdo.orden_lista_espera if acuerdo else None,
            "monto_aprobado": priorizaciones.dinero(acuerdo.monto_aprobado) if acuerdo else None,
            "juridico_procedente": bool(juridico and juridico.estado == "emitido"
                                        and juridico.resultado == "procedente"),
            "tecnico_procede": bool(tecnico and tecnico.estado == "emitido" and tecnico.resultado == "procede"),
        })
    return filas


def _no_procedentes(sesion: Session, priorizacion: Priorizacion, acuerdos: list[dict]) -> list[dict]:
    """Solicitudes de la convocatoria que no llegaron a aprobarse, con su motivo (solo lo ve el comité)."""
    filas = [{"folio": a["folio"], "nombre": a["nombre"], "motivo": a["motivo"] or "No aprobada por el comité"}
             for a in acuerdos if a["decision"] == "no_aprobada"]
    en_propuesta = {a["solicitud_id"] for a in acuerdos}
    for solicitud in sesion.scalars(select(Solicitud).where(
            Solicitud.publicacion_id == priorizacion.publicacion_id, Solicitud.estado == "no_procedente")
            .order_by(Solicitud.id)):
        folio = folios.folio_de(sesion, solicitud.id)
        if solicitud.id in en_propuesta or folio is None:
            continue
        juridico = sesion.scalar(select(DictamenJuridico).where(DictamenJuridico.solicitud_id == solicitud.id))
        tecnico = sesion.scalar(select(DictamenTecnico).where(DictamenTecnico.solicitud_id == solicitud.id))
        motivo = (juridico.motivo if juridico and juridico.resultado == "no_procedente" else
                  tecnico.fundamento if tecnico and tecnico.resultado == "no_procede" else "No procedente")
        filas.append({"folio": folio.valor, "nombre": priorizaciones._nombre(solicitud), "motivo": motivo})
    return filas


def contexto(sesion: Session, publicacion_id: int) -> dict:
    priorizacion = _priorizacion(sesion, publicacion_id)
    acta = obtener_acta(sesion, priorizacion)
    activos = integrantes_activos(sesion)
    votos = {v.integrante_id: v for v in sesion.scalars(select(VotoComite).where(
        VotoComite.acta_id == acta.id))} if acta is not None else {}
    acuerdos = _acuerdos_efectivos(sesion, priorizacion, acta)
    aprobadas = [a for a in acuerdos if a["decision"] == "aprobada"]
    monto = sum((Decimal(a["monto"]) for a in aprobadas), Decimal("0"))
    return {
        "convocatoria": priorizaciones.resumen_convocatoria(sesion, priorizaciones.convocatoria(sesion, publicacion_id)),
        "priorizacion": {"estado": priorizacion.estado, "presupuesto_total": priorizaciones.dinero(priorizacion.presupuesto_total),
                         "cupos_maximos": priorizacion.cupos_maximos},
        "acta": {"estado": acta.estado if acta else "sin_acta", "numero_acuerdo": acta.numero_acuerdo if acta else "",
                 "fecha_sesion": acta.fecha_sesion if acta else None, "emitida_en": acta.emitida_en if acta else None,
                 "quorum_requerido": quorum_requerido(len(activos))},
        "integrantes": [{"id": i.id, "nombre": i.nombre, "cargo": i.cargo, "ficticio": i.ficticio,
                         "presente": bool(votos.get(i.id) and votos[i.id].presente),
                         "voto": votos[i.id].voto if i.id in votos else None} for i in activos],
        "acuerdos": acuerdos,
        "listados": {
            "aprobados": [{"folio": a["folio"], "nombre": a["nombre"]} for a in aprobadas],
            "lista_espera": [{"folio": a["folio"], "nombre": a["nombre"]} for a in acuerdos
                             if a["decision"] == "lista_espera"],
            "no_procedentes": _no_procedentes(sesion, priorizacion, acuerdos),
        },
        "resumen": {"aprobadas": len(aprobadas), "monto_aprobado": str(monto), **_conteo_votos(sesion, acta)},
        "nota": NOTA_INTEGRANTES,
    }


def validar(sesion: Session, priorizacion: Priorizacion, acta: ActaComite) -> list[dict]:
    """Reglas de HU-15-CA-2 y CA-4. Devuelve la lista de campos con problema."""
    errores = []
    acuerdos = _acuerdos_efectivos(sesion, priorizacion, acta)
    aprobadas = [a for a in acuerdos if a["decision"] == "aprobada"]
    if len(aprobadas) > priorizacion.cupos_maximos:
        errores.append({"campo": "acuerdos", "mensaje":
                        f"Las aprobadas ({len(aprobadas)}) superan los cupos ({priorizacion.cupos_maximos})."})
    monto = sum((Decimal(a["monto"]) for a in aprobadas), Decimal("0"))
    if monto > priorizacion.presupuesto_total:
        errores.append({"campo": "acuerdos", "mensaje":
                        f"El monto aprobado ({monto}) supera el presupuesto ({priorizacion.presupuesto_total})."})
    for a in aprobadas:
        if not a["juridico_procedente"]:
            errores.append({"campo": f"acuerdos.{a['solicitud_id']}", "mensaje":
                            f"La solicitud {a['folio']} no tiene dictamen jurídico procedente: no se puede aprobar."})
    activos = integrantes_activos(sesion)
    cuenta = _conteo_votos(sesion, acta)
    requerido = quorum_requerido(len(activos))
    if cuenta["presentes"] < requerido:
        errores.append({"campo": "votos", "mensaje":
                        f"No hay quórum: están presentes {cuenta['presentes']} y se requieren {requerido}."})
    elif cuenta["a_favor"] <= cuenta["en_contra"]:
        errores.append({"campo": "votos", "mensaje":
                        f"Los votos a favor ({cuenta['a_favor']}) no superan a los en contra ({cuenta['en_contra']})."})
    if acta.fecha_sesion is None:
        errores.append({"campo": "fecha_sesion", "mensaje": "Captura la fecha de la sesión."})
    return errores


def _numero_acuerdo(sesion: Session, priorizacion: Priorizacion) -> str:
    publicacion = priorizaciones.convocatoria(sesion, priorizacion.publicacion_id)
    corta = publicacion.programa.clave_corta or "PB"
    return f"ACUERDO-{corta}-{publicacion.vigencia_inicio.year}-{priorizacion.id:03d}"


def _pdf(sesion: Session, acta: ActaComite, priorizacion: Priorizacion, acuerdos: list[dict],
         nombre_usuario: str) -> bytes:
    publicacion = priorizaciones.convocatoria(sesion, priorizacion.publicacion_id)
    votos = {v.integrante_id: v for v in sesion.scalars(select(VotoComite).where(VotoComite.acta_id == acta.id))}
    cuenta = _conteo_votos(sesion, acta)
    lineas = [
        "PROBOSQUE - ACTA DEL COMITÉ",
        f"Número de acuerdo: {acta.numero_acuerdo}",
        f"Fecha de la sesión: {acta.fecha_sesion.strftime('%d/%m/%Y')}    "
        f"Emitida: {acta.emitida_en.astimezone(ZONA).strftime('%d/%m/%Y %H:%M')}",
        f"Convocatoria: {publicacion.titulo} ({publicacion.programa.nombre})",
        f"Secretaría Técnica: {nombre_usuario}",
        "Integrantes (registros de demostración ficticios):",
    ]
    for integrante in integrantes_activos(sesion):
        v = votos.get(integrante.id)
        estado = "no asistió" if v is None or not v.presente else f"voto: {v.voto.replace('_', ' ')}"
        lineas.append(f"  - {integrante.nombre} ({integrante.cargo}): {estado}")
    lineas += [f"Quórum requerido: {acta.quorum_requerido}    Presentes: {cuenta['presentes']}    "
               f"A favor: {cuenta['a_favor']}    En contra: {cuenta['en_contra']}    "
               f"Abstenciones: {cuenta['abstencion']}"]
    for decision in DECISIONES:
        filas = [a for a in acuerdos if a["decision"] == decision]
        lineas.append(f"{ETIQUETA_DECISION[decision].upper()} ({len(filas)}):")
        for a in filas:
            extra = f" · lugar {a['orden_lista_espera']} en lista de espera" if decision == "lista_espera" else ""
            cambio = " · modifica la propuesta" if a["modifica_propuesta"] else ""
            lineas.append(f"  - {a['folio']} · puntaje {a['puntaje']}{extra}{cambio}")
    total = sum((Decimal(a["monto_aprobado"]) for a in acuerdos if a["decision"] == "aprobada"), Decimal("0"))
    lineas.append(f"Monto total aprobado: ${total:,.2f}  (presupuesto ${priorizacion.presupuesto_total:,.2f})")
    return construir_pdf(lineas)


def emitir_acta(sesion: Session, publicacion_id: int, usuario: Usuario) -> ActaComite:
    priorizacion = _priorizacion(sesion, publicacion_id)
    if priorizacion.estado == "cerrada":
        raise Conflicto("El acta ya fue emitida y no se puede modificar.")
    acta = _acta_editable(sesion, priorizacion)
    guardar_acuerdos(sesion, publicacion_id, usuario, {})  # materializa lo propuesto que no se tocó
    errores = validar(sesion, priorizacion, acta)
    if errores:
        raise DatosInvalidos("No se puede emitir el acta.", errores)
    items = {i.solicitud_id: i for i in _items(sesion, priorizacion)}
    acuerdos = list(sesion.scalars(select(AcuerdoComite).where(AcuerdoComite.acta_id == acta.id)))
    espera = 0
    for acuerdo in sorted(acuerdos, key=lambda a: items[a.solicitud_id].posicion):
        item = items[acuerdo.solicitud_id]
        acuerdo.monto_aprobado = item.monto if acuerdo.decision == "aprobada" else None
        if acuerdo.decision == "lista_espera":
            espera += 1
            acuerdo.orden_lista_espera = espera
        else:
            acuerdo.orden_lista_espera = None
    acta.estado = "emitida"
    acta.numero_acuerdo = _numero_acuerdo(sesion, priorizacion)
    acta.quorum_requerido = quorum_requerido(len(integrantes_activos(sesion)))
    acta.emitida_por_id = usuario.id
    acta.emitida_en = datetime.now(ZONA)
    sesion.flush()
    efectivos = _acuerdos_efectivos(sesion, priorizacion, acta)
    nombre = " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))
    archivo = guardar_archivo(sesion, f"acta-comite-{acta.numero_acuerdo}.pdf",
                              _pdf(sesion, acta, priorizacion, efectivos, nombre))
    acta.archivo_id = archivo.id
    for acuerdo in acuerdos:
        solicitud = sesion.get(Solicitud, acuerdo.solicitud_id)
        solicitud.estado = acuerdo.decision
        expediente = exp.de_solicitud(sesion, solicitud)
        exp.agregar_documento(sesion, expediente, archivo.id, "acta_comite", f"Acta del comité {acta.numero_acuerdo}")
        cuerpo = [f"Folio {expediente.folio}: el comité resolvió su solicitud como "
                  f"«{ETIQUETA_DECISION[acuerdo.decision]}» (acuerdo {acta.numero_acuerdo}, sesión del "
                  f"{acta.fecha_sesion.strftime('%d/%m/%Y')})."]
        if acuerdo.decision == "lista_espera":
            cuerpo.append(f"Su lugar en la lista de espera es el {acuerdo.orden_lista_espera}.")
        if acuerdo.motivo:
            cuerpo.append(f"Motivo: {acuerdo.motivo}")
        correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="acta_comite",
                      asunto=f"Resultado del comité para su solicitud {expediente.folio}",
                      cuerpo="\n".join(cuerpo), solicitud_id=solicitud.id)
    priorizacion.estado = "cerrada"
    sesion.flush()
    registrar(sesion, accion="acta_comite_emitida", recurso=f"convocatoria:{publicacion_id}", resultado="exitoso",
              detalle=acta.numero_acuerdo, usuario_id=usuario.id)
    return acta


def archivo_id(sesion: Session, publicacion_id: int) -> int:
    priorizacion = priorizaciones.obtener(sesion, publicacion_id)
    acta = obtener_acta(sesion, priorizacion) if priorizacion else None
    if acta is None or acta.estado != "emitida" or not acta.archivo_id:
        raise NoEncontrado("El acta todavía no fue emitida.")
    return acta.archivo_id


def convocatorias(sesion: Session) -> list[dict]:
    """Convocatorias cuya propuesta ya llegó al comité (enviada o cerrada)."""
    filas = []
    for priorizacion in sesion.scalars(select(Priorizacion).where(Priorizacion.estado != "propuesta")
                                       .order_by(Priorizacion.id.desc())):
        publicacion = priorizaciones.convocatoria(sesion, priorizacion.publicacion_id)
        acta = obtener_acta(sesion, priorizacion)
        filas.append({"id": publicacion.id, "titulo": publicacion.titulo, "programa": publicacion.programa.nombre,
                      "estado": priorizacion.estado, "enviada_en": priorizacion.enviada_en,
                      "acta": acta.estado if acta else "sin_acta",
                      "numero_acuerdo": acta.numero_acuerdo if acta else ""})
    return filas
