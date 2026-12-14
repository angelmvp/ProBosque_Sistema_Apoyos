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
from app.servicios.apoyos.calculo import superficie_apoyable
from app.servicios.archivos.almacenamiento import guardar_archivo
from app.servicios.archivos.pdf_documento import Columna, DocumentoPdf
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.comite.modelos import ActaComite, AcuerdoComite, IntegranteComite, VotoComite
from app.servicios.expedientes.modelos import Expediente
from app.servicios.juridico.modelos import DictamenJuridico
from app.servicios.priorizacion import servicio as priorizaciones
from app.servicios.priorizacion.modelos import Priorizacion, PriorizacionItem
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.modelos import DictamenTecnico
from app.servicios.solicitudes import folios
from app.servicios.solicitudes.modelos import Solicitud

DECISIONES = ("aprobada", "lista_espera", "no_aprobada")
VOTOS = ("a_favor", "en_contra", "abstencion")
ETIQUETA_DECISION = {"aprobada": "Aprobada", "lista_espera": "Lista de espera", "no_aprobada": "No aprobada"}
ETIQUETA_VOTO = {"a_favor": "A favor", "en_contra": "En contra", "abstencion": "Abstención"}
NOTA_INTEGRANTES = ("La Secretaría Técnica captura la asistencia y los votos de las personas integrantes del "
                    "Comité de Admisión y Seguimiento.")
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
    Cambiar lo propuesto exige motivo (HU-15-CA-3), salvo al aprobar (equipo, 2026-12-14)."""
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
        elif decision != "aprobada" and _cambia(items[solicitud_id], decision) and not (acuerdo.get("motivo") or "").strip():
            errores.append({"campo": f"{campo}.motivo",
                            "mensaje": "Rechazar o pasar a lista de espera frente a la propuesta exige motivo."})
        else:
            recibidos[solicitud_id] = (decision, (acuerdo.get("motivo") or "").strip())
    if "fecha_sesion" in datos and datos["fecha_sesion"] is not None:
        if datos["fecha_sesion"] < fecha_hoy():
            errores.append({"campo": "fecha_sesion", "mensaje": "La fecha de la sesión no puede ser anterior a hoy."})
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
        acuerdo.decision, acuerdo.motivo = decision, "" if decision == "aprobada" else motivo  # aprobada: sin motivo
        acuerdo.modifica_propuesta = _cambia(item, decision)
    sesion.flush()
    return acta


def actualizar_corte(sesion: Session, publicacion_id: int, usuario: Usuario, monto) -> Priorizacion:
    """Monto autorizado para el corte: se recalcula qué solicitudes caben y los acuerdos que siguen la propuesta
    (los que el comité ya cambió con motivo se respetan). El presupuesto de la convocatoria no se modifica."""
    priorizacion = _priorizacion(sesion, publicacion_id)
    if priorizacion.estado == "cerrada":
        raise Conflicto("El acta ya fue emitida y no se puede modificar el monto del corte.")
    por_solicitud = {i.solicitud_id: i for i in priorizaciones.recalcular_corte(sesion, priorizacion, monto, usuario)}
    acta = obtener_acta(sesion, priorizacion)
    if acta is not None:
        for acuerdo in sesion.scalars(select(AcuerdoComite).where(AcuerdoComite.acta_id == acta.id)):
            item = por_solicitud.get(acuerdo.solicitud_id)
            if item is None:
                continue
            if not acuerdo.modifica_propuesta:
                acuerdo.decision = _EQUIVALENTE[item.resultado_propuesto]
            acuerdo.modifica_propuesta = _cambia(item, acuerdo.decision)
        sesion.flush()
    return priorizacion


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
        expediente_id = sesion.scalar(select(Expediente.id).where(Expediente.solicitud_id == item.solicitud_id))
        filas.append({
            "solicitud_id": item.solicitud_id, "expediente_id": expediente_id, "posicion": item.posicion,
            "folio": folio.valor if folio else None,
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
        "priorizacion": {"estado": priorizacion.estado,
                         "presupuesto_total": priorizaciones.dinero(priorizacion.presupuesto_total),
                         "presupuesto_publicado": priorizaciones.dinero(priorizacion.presupuesto_total),
                         "monto_autorizado": priorizaciones.dinero(priorizaciones.monto_del_corte(priorizacion)),
                         "monto_autorizado_editado": priorizacion.monto_autorizado is not None,
                         "editable": priorizacion.estado != "cerrada"},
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
    monto = sum((Decimal(a["monto"]) for a in aprobadas), Decimal("0"))
    autorizado = priorizaciones.monto_del_corte(priorizacion)
    if monto > autorizado:
        errores.append({"campo": "acuerdos", "mensaje":
                        f"El monto aprobado ({monto}) supera el monto autorizado para el corte ({autorizado})."})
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
    elif acta.fecha_sesion < fecha_hoy():  # se guardó otro día y no se emitió
        errores.append({"campo": "fecha_sesion", "mensaje": "La fecha de la sesión no puede ser anterior a hoy."})
    return errores


def _numero_acuerdo(sesion: Session, priorizacion: Priorizacion) -> str:
    publicacion = priorizaciones.convocatoria(sesion, priorizacion.publicacion_id)
    corta = publicacion.programa.clave_corta or "PB"
    return f"ACUERDO-{corta}-{publicacion.vigencia_inicio.year}-{priorizacion.id:03d}"


def _presidencia(sesion: Session) -> str:
    """El catálogo de prueba no marca presidencia: firma la primera persona integrante activa."""
    return next((i.nombre for i in integrantes_activos(sesion)), "")


def _pdf(sesion: Session, acta: ActaComite, priorizacion: Priorizacion, acuerdos: list[dict],
         nombre_usuario: str) -> bytes:
    """Acta con el formato de los listados oficiales de PROBOSQUE (como «Solicitudes aprobadas Procarbono 2017»):
    hoja horizontal, tablas enmarcadas en negro y en mayúsculas, con el total de superficie y monto."""
    publicacion = priorizaciones.convocatoria(sesion, priorizacion.publicacion_id)
    programa = f"{publicacion.programa.nombre} {publicacion.vigencia_inicio.year}"
    votos = {v.integrante_id: v for v in sesion.scalars(select(VotoComite).where(VotoComite.acta_id == acta.id))}
    cuenta = _conteo_votos(sesion, acta)
    doc = DocumentoPdf(pie=f"PROBOSQUE · Acta {acta.numero_acuerdo} · Documento de demostración")

    def renglon_solicitud(numero: str, a: dict, monto) -> tuple[list[str], Decimal]:
        solicitud = sesion.get(Solicitud, a["solicitud_id"])
        datos = solicitud.datos_501 or {}
        region = solicitud.region.nombre.removeprefix("Región ").replace(" ", "-", 1)
        hectareas = superficie_apoyable(sesion, solicitud)
        return [numero, region, a["folio"], (datos.get("tipo_persona") or "—").replace("_", " "),
                datos.get("predio_nombre") or "—", solicitud.municipio.nombre, a["nombre"],
                hectareas_texto(hectareas), str(a["puntaje"]), pesos(monto)], hectareas

    def hectareas_texto(valor: Decimal) -> str:
        return f"{valor.normalize():f}"

    def pesos(valor) -> str:
        return f"${Decimal(valor):,.2f}" if valor is not None else "—"

    columnas = [Columna("No.", 0.55, "centro"), Columna("Región", 1.2), Columna("Folio", 1.05, "centro"),
                Columna("Régimen", 1.05), Columna("Nombre del predio", 2.6), Columna("Municipio", 1.3),
                Columna("Nombre del propietario o representante", 2.4), Columna("Superficie (ha)", 0.85, "centro"),
                Columna("Puntaje", 0.7, "centro"), Columna("Monto", 1.1, "derecha")]

    doc.titulo(f"Acta de acuerdos del Comité de Admisión y Seguimiento · {programa}", 11)
    doc.tabla([Columna("Número de acuerdo", 1.2, "centro"), Columna("Convocatoria", 2.4),
               Columna("Fecha de la sesión", 1, "centro"), Columna("Emitida", 1.1, "centro"),
               Columna("Secretaría Técnica", 1.8)],
              [[acta.numero_acuerdo, publicacion.titulo, acta.fecha_sesion.strftime("%d/%m/%Y"),
                acta.emitida_en.astimezone(ZONA).strftime("%d/%m/%Y %H:%M"), nombre_usuario]])

    doc.titulo("Asistencia y votación")
    filas = []
    for n, integrante in enumerate(integrantes_activos(sesion), start=1):
        v = votos.get(integrante.id)
        presente = v is not None and v.presente
        filas.append([str(n), integrante.nombre, integrante.cargo, "Presente" if presente else "No asistió",
                      ETIQUETA_VOTO.get(v.voto, "—") if presente and v.voto else "—"])
    doc.tabla([Columna("No.", 0.4, "centro"), Columna("Integrante", 3), Columna("Cargo", 1.6),
               Columna("Asistencia", 1.2, "centro"), Columna("Voto", 1.2, "centro")], filas, ancho=520)
    doc.tabla([Columna("Quórum requerido", 1, "centro"), Columna("Presentes", 1, "centro"),
               Columna("A favor", 1, "centro"), Columna("En contra", 1, "centro"),
               Columna("Abstenciones", 1, "centro")],
              [[str(acta.quorum_requerido), str(cuenta["presentes"]), str(cuenta["a_favor"]),
                str(cuenta["en_contra"]), str(cuenta["abstencion"])]], ancho=520)

    aprobadas = [a for a in acuerdos if a["decision"] == "aprobada"]
    filas, hectareas, total = [], Decimal("0"), Decimal("0")
    for n, a in enumerate(aprobadas, start=1):
        fila, ha = renglon_solicitud(str(n), a, a["monto_aprobado"])
        filas.append(fila)
        hectareas += ha
        total += Decimal(a["monto_aprobado"])
    doc.titulo(f"Solicitudes aprobadas {programa}")
    doc.tabla(columnas, filas, total=[""] * 7 + [hectareas_texto(hectareas), "", pesos(total)],
              vacio="Sin solicitudes aprobadas.")

    espera = sorted((a for a in acuerdos if a["decision"] == "lista_espera"),
                    key=lambda a: a["orden_lista_espera"] or 0)
    doc.titulo(f"Lista de espera {programa}")
    doc.tabla([Columna("Lugar", 0.55, "centro")] + columnas[1:],
              [renglon_solicitud(str(a["orden_lista_espera"] or "—"), a, a["monto"])[0] for a in espera],
              vacio="Sin solicitudes en lista de espera.")

    no_procedentes = _no_procedentes(sesion, priorizacion, acuerdos)
    doc.titulo(f"Solicitudes no aprobadas y no procedentes {programa}")
    doc.tabla([Columna("No.", 0.55, "centro"), Columna("Folio", 1.05, "centro"),
               Columna("Nombre del propietario o representante", 2.6), Columna("Motivo", 6)],
              [[str(n), x["folio"], x["nombre"], x["motivo"]] for n, x in enumerate(no_procedentes, start=1)],
              vacio="Sin solicitudes no aprobadas.")

    autorizado = priorizaciones.monto_del_corte(priorizacion)
    doc.parrafo(f"Presupuesto estimado publicado {pesos(priorizacion.presupuesto_total)} · monto autorizado por el "
                f"comité para el corte {pesos(autorizado)} · monto aprobado {pesos(total)} · restante "
                f"{pesos(autorizado - total)} · solicitudes aprobadas {len(aprobadas)}. El comité resolvió las solicitudes en los "
                "términos de esta acta y autorizó la publicación de los listados. El acta es definitiva.")
    presentes = [(i.nombre, i.cargo) for i in integrantes_activos(sesion)
                 if (v := votos.get(i.id)) is not None and v.presente]
    for inicio in range(0, len(presentes), 3):
        doc.firmas(presentes[inicio:inicio + 3])
    doc.firmas([(nombre_usuario, "Secretaría Técnica del Comité"), (_presidencia(sesion), "Presidencia del Comité")])
    return doc.construir()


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
        if acuerdo.decision == "aprobada":
            exp.agregar_pdf(sesion, expediente, f"constancia-aprobacion-{expediente.folio}.pdf", [
                "PROBOSQUE - CONSTANCIA DE APROBACIÓN EN EL PROGRAMA (documento de demostración)",
                f"Folio: {expediente.folio}", f"Programa: {expediente.programa.nombre}",
                f"Persona beneficiaria: {priorizaciones._nombre(solicitud)}",
                f"Monto aprobado: ${acuerdo.monto_aprobado}",
                f"Acuerdo del comité: {acta.numero_acuerdo}",
                f"Fecha de la sesión: {acta.fecha_sesion.strftime('%d/%m/%Y')}"],
                "constancia_aprobacion", "Constancia de aprobación en el programa",
                [(nombre, "Secretaría Técnica del Comité"), (_presidencia(sesion), "Presidencia del Comité")])
        item = items[acuerdo.solicitud_id]
        exp.minuta_de_paso(sesion, expediente, "Resolución del comité", "comite", [
            f"Acuerdo {acta.numero_acuerdo}, sesión del {acta.fecha_sesion.strftime('%d/%m/%Y')}.",
            f"Decisión: {ETIQUETA_DECISION[acuerdo.decision]}.",
            f"Puntaje: {item.puntaje}. Posición en la priorización: {item.posicion}.",
            *([f"Monto aprobado: ${acuerdo.monto_aprobado}."] if acuerdo.decision == "aprobada" else []),
            *([f"Lugar en la lista de espera: {acuerdo.orden_lista_espera}."]
              if acuerdo.decision == "lista_espera" else []),
            *([f"Motivo: {acuerdo.motivo}"] if acuerdo.motivo else [])], nombre,
            documentos=[f"Acta del comité {acta.numero_acuerdo}",
                        *(["Constancia de aprobación en el programa"] if acuerdo.decision == "aprobada" else [])])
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
