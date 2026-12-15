"""HU-11: dictamen técnico de elegibilidad."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA
from app.servicios import programas
from app.servicios.apoyos import calculo
from app.servicios.archivos.almacenamiento import guardar_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.seguimiento import expediente as exp, poligonos, visitas
from app.servicios.seguimiento.fundamento import fundamento_legal, fundamento_manual_activo
from app.servicios.seguimiento.modelos import DictamenTecnico
from app.servicios.solicitudes.modelos import Recepcion, Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

CRITERIOS_MANUALES = ("zona_elegible", "vegetacion_acorde")
ETIQUETAS = {
    "superficie_coincide": "Superficie del polígono coincide con la declarada",
    "zona_elegible": "Predio ubicado en zona elegible",
    "vegetacion_acorde": "Condición de la vegetación acorde al programa",
    "evidencia_fotografica": "Evidencia fotográfica de la visita adjunta",
}
# D10: datos de viabilidad que el técnico fija al emitir y que usa el puntaje (HU-13).
CRITERIOS_VIABILIDAD = {
    "zona_prioritaria": "Alto potencial, parte alta de cuenca u origen de manantial",
    "sin_sobreposicion": "Sin sobreposición con otros apoyos",
    "primera_vez": "Primera vez: sin apoyo previo",
}
RESTRICCION_PSA = "El predio ya recibe pago por servicios ambientales de otro programa."


def obtener(sesion: Session, solicitud_id: int) -> DictamenTecnico | None:
    return sesion.scalar(select(DictamenTecnico).where(DictamenTecnico.solicitud_id == solicitud_id))


def elegibles_para_dictamen(sesion: Session) -> list[Solicitud]:
    """Solicitudes con folio en etapa técnica. Incluye las `no_procedente` con dictamen técnico
    emitido (D14), para que el técnico no las pierda de vista; las que quedaron `no_procedente`
    por vencer el plazo de faltantes (HU-08) no tienen dictamen y no aparecen."""
    con_dictamen = select(DictamenTecnico.solicitud_id)
    return [s for s in sesion.scalars(
        select(Solicitud).where(
            Solicitud.estado.in_(("recibida", "dictaminada"))
            | ((Solicitud.estado == "no_procedente") & Solicitud.id.in_(con_dictamen)))
        .order_by(Solicitud.id))]


def contexto(sesion: Session, solicitud: Solicitud) -> dict:
    """Lo que el técnico necesita ver: qué está completo y los criterios automáticos."""
    visita = visitas.ultima_de(sesion, solicitud.id)
    poligono = poligonos.obtener(sesion, solicitud.id)
    realizada = visita is not None and visita.estado == "realizada"
    pendientes = []
    if solicitud.estado not in {"recibida", "dictaminada", "no_procedente"} or (
            solicitud.estado == "no_procedente" and obtener(sesion, solicitud.id) is None):
        pendientes.append("La solicitud todavía no tiene folio.")
    if not realizada:
        pendientes.append("Falta cerrar la visita técnica con su diagnóstico.")
    if poligono is None:
        pendientes.append("Falta registrar el polígono del predio.")
    elif poligonos.falta_validacion(poligono):  # HU-10.5
        pendientes.append(
            "La Delegación devolvió el polígono al técnico de campo para corregirlo."
            if poligono.validacion == "devuelto" else "Falta que la Delegación valide el polígono.")
    automaticos = {
        "superficie_coincide": bool(poligono and poligonos.coincide_con_declarada(poligono)),
        "evidencia_fotografica": bool(realizada and visita.evidencias),
    }
    return {
        "expediente_completo": not pendientes, "pendientes": pendientes, "automaticos": automaticos,
        "poligono": poligonos.a_dict(poligono) if poligono else None,
        "visita": _visita(sesion, visita) if visita else None,
        # Pedido del equipo: lo capturado en la solicitud para compararlo con el polígono y la visita.
        "declarado": _declarado(solicitud),
        "recepcion": _recepcion(sesion, solicitud),
        "etiquetas": ETIQUETAS,
        "sah": _opciones_sah() if solicitud.programa.clave == programas.SAH else None,
        "fundamento_manual_activo": fundamento_manual_activo(),
        "fundamento_legal": fundamento_legal(solicitud.programa.clave, solicitud.programa.nombre),
    }


def _opciones_sah() -> dict:
    """Lo que el dictaminador captura solo en SAH: la cuenca y la tabla de puntaje de sus reglas."""
    return {"cuencas": [{"clave": clave, "nombre": c.nombre} for clave, c in programas.CUENCAS.items()],
            "criterios": [{"clave": clave, "criterio": criterio,
                           "opciones": [{"clave": o, "nombre": n} for o, n, _puntos in opciones]}
                          for clave, criterio, opciones in programas.CRITERIOS_SAH]}


def _capturado_sah(criterios: dict) -> dict:
    """Cuenca y criterios de SAH, sin valores que no estén en la tabla."""
    capturado = criterios.get("sah") or {}
    cuenca = criterios.get("cuenca")
    return {"cuenca": cuenca if cuenca in programas.CUENCAS else "",
            "sah": {clave: capturado[clave] for clave, _criterio, opciones in programas.CRITERIOS_SAH
                    if capturado.get(clave) in {o[0] for o in opciones}}}


def _nombre(usuario: Usuario | None) -> str:
    if usuario is None:
        return ""
    return " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))


def _visita(sesion: Session, visita) -> dict:
    evidencias = []
    for archivo_id in visita.evidencias:
        archivo = sesion.get(Archivo, archivo_id)
        evidencias.append({"id": archivo_id, "url": f"/api/visitas/{visita.id}/evidencias/{archivo_id}",
                           "nombre": archivo.nombre_original if archivo else "",
                           "tipo_mime": archivo.tipo_mime if archivo else ""})
    return {"id": visita.id, "estado": visita.estado, "diagnostico": visita.diagnostico,
            "fecha_programada": visita.fecha_programada, "cerrada_en": visita.cerrada_en,
            "tecnico": _nombre(sesion.get(Usuario, visita.tecnico_id)), "evidencias": evidencias}


def _declarado(solicitud: Solicitud) -> dict:
    datos = solicitud.datos_501 or {}
    return {"predio": datos.get("predio_nombre", ""), "localidad": datos.get("poblacion_localidad", ""),
            "codigo_postal": datos.get("predio_codigo_postal", ""), "municipio": solicitud.municipio.nombre,
            "superficie_ha": datos.get("superficie_total", "")}


def _recepcion(sesion: Session, solicitud: Solicitud) -> dict | None:
    recepcion = sesion.scalar(select(Recepcion).where(Recepcion.solicitud_id == solicitud.id))
    if recepcion is None:
        return None
    return {"observacion": recepcion.observacion, "recibida_en": recepcion.recibida_en,
            "receptor": _nombre(sesion.get(Usuario, recepcion.receptor_id))}


def a_dict(dictamen: DictamenTecnico | None) -> dict | None:
    if dictamen is None:
        return None
    return {"id": dictamen.id, "solicitud_id": dictamen.solicitud_id, "criterios": dictamen.criterios,
            "resultado": dictamen.resultado, "fundamento": dictamen.fundamento,
            "observaciones": dictamen.observaciones, "restriccion": dictamen.restriccion,
            "estado": dictamen.estado, "emitido_en": dictamen.emitido_en,
            "archivo_id": dictamen.archivo_id}


def guardar_borrador(sesion: Session, solicitud: Solicitud, usuario: Usuario, datos: dict) -> DictamenTecnico:
    dictamen = obtener(sesion, solicitud.id)
    if dictamen is not None and dictamen.estado == "emitido":
        raise Conflicto("El dictamen ya fue emitido y no se puede modificar.")
    if solicitud.estado != "recibida":
        raise Conflicto("Solo se dictamina una solicitud con folio.")
    if dictamen is None:
        dictamen = DictamenTecnico(solicitud_id=solicitud.id, elaborado_por_id=usuario.id)
        sesion.add(dictamen)
    resultado = (datos.get("resultado") or "").strip()
    if resultado not in {"", "procede", "no_procede"}:
        raise DatosInvalidos("El resultado debe ser «procede» o «no_procede».")
    dictamen.criterios = {
        **{clave: bool((datos.get("criterios") or {}).get(clave)) for clave in CRITERIOS_MANUALES},
        "recibe_otro_pago_ambiental": bool((datos.get("criterios") or {}).get("recibe_otro_pago_ambiental")),
        **{clave: bool((datos.get("criterios") or {}).get(clave)) for clave in CRITERIOS_VIABILIDAD},
        "observaciones_viabilidad": str((datos.get("criterios") or {}).get("observaciones_viabilidad") or "").strip(),
    }
    if solicitud.programa.clave == programas.SAH:
        dictamen.criterios = {**dictamen.criterios, **_capturado_sah(datos.get("criterios") or {})}
    dictamen.resultado = resultado
    dictamen.fundamento = (datos.get("fundamento") or "").strip()
    dictamen.observaciones = (datos.get("observaciones") or "").strip()
    dictamen.elaborado_por_id = usuario.id
    sesion.flush()
    return dictamen


def emitir(sesion: Session, solicitud: Solicitud, usuario: Usuario, datos: dict) -> DictamenTecnico:
    """Emite el dictamen con resultado, fundamento y fecha. Si el predio ya recibe otro pago por
    servicios ambientales se registra la restricción y el resultado es no favorable (CA-2)."""
    if solicitud.estado != "recibida":
        raise Conflicto("Solo se dictamina una solicitud con folio que no haya sido dictaminada.")
    ctx = contexto(sesion, solicitud)
    if not ctx["expediente_completo"]:
        raise Conflicto("El expediente no está completo: " + " ".join(ctx["pendientes"]))
    dictamen = guardar_borrador(sesion, solicitud, usuario, datos)
    criterios = {**dictamen.criterios, **ctx["automaticos"]}
    dictamen.criterios = criterios
    poligono = poligonos.obtener(sesion, solicitud.id)
    errores = []
    if fundamento_manual_activo() and not dictamen.fundamento:
        errores.append({"campo": "fundamento", "mensaje": "El fundamento es obligatorio."})
    if criterios["recibe_otro_pago_ambiental"]:
        dictamen.resultado = "no_procede"
        dictamen.restriccion = RESTRICCION_PSA
    else:
        dictamen.restriccion = ""
        if dictamen.resultado not in {"procede", "no_procede"}:
            errores.append({"campo": "resultado", "mensaje": "Elige el resultado del dictamen."})
        elif dictamen.resultado == "procede":
            fallan = [ETIQUETAS[c] for c in ETIQUETAS if not criterios.get(c)]
            if not poligono.elegible:
                fallan.append("El polígono no es elegible: " + poligono.motivo)
            if fallan:
                errores.append({"campo": "resultado",
                                "mensaje": "No puede proceder: no se cumple " + "; ".join(fallan) + "."})
            if solicitud.programa.clave == programas.SAH:
                if not criterios.get("cuenca"):
                    errores.append({"campo": "cuenca", "mensaje": "Elige la cuenca del predio."})
                if len(criterios.get("sah") or {}) < len(programas.CRITERIOS_SAH):
                    errores.append({"campo": "sah", "mensaje": "Captura todos los criterios de puntaje."})
    if errores:
        raise DatosInvalidos("No se puede emitir el dictamen.", errores)
    dictamen.estado = "emitido"
    dictamen.emitido_en = datetime.now(ZONA)
    dictamen.elaborado_por_id = usuario.id
    expediente = exp.de_solicitud(sesion, solicitud)
    nombre = " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))
    marca = lambda ok: "Sí" if ok else "No"  # noqa: E731
    lineas = [
        "PROBOSQUE - DICTAMEN TÉCNICO DE ELEGIBILIDAD",
        f"Folio: {expediente.folio}    Programa: {solicitud.programa.nombre}",
        f"Fecha de emisión: {dictamen.emitido_en.astimezone(ZONA).strftime('%d/%m/%Y %H:%M')}    "
        f"Técnico dictaminador: {nombre}",
        *[f"{ETIQUETAS[c]}: {marca(criterios.get(c))}" for c in ETIQUETAS],
        f"Superficie del polígono: {poligono.superficie_calculada_ha:.4f} ha "
        f"(declarada: {poligono.superficie_declarada_ha} ha)",
        *([f"{texto}: {marca(criterios.get(c))}" for c, texto in CRITERIOS_VIABILIDAD.items()]
          if solicitud.programa.clave != programas.SAH else
          [f"{criterio}: {next((n for o, n, _p in opciones if o == (criterios.get('sah') or {}).get(clave)), 'Sin dato')}"
           for clave, criterio, opciones in programas.CRITERIOS_SAH]),
        *([f"Cuenca: {programas.CUENCAS[criterios['cuenca']].nombre}"] if criterios.get("cuenca") else []),
        *([f"Observaciones de viabilidad: {criterios['observaciones_viabilidad']}"]
          if criterios.get("observaciones_viabilidad") else []),
        f"RESULTADO: {'PROCEDE' if dictamen.resultado == 'procede' else 'NO PROCEDE'}",
        f"Fundamento legal: {ctx['fundamento_legal']}",
        *([f"Fundamento: {dictamen.fundamento}"] if fundamento_manual_activo() else []),
        *([f"Restricción: {dictamen.restriccion}"] if dictamen.restriccion else []),
        f"Observaciones: {dictamen.observaciones or 'Sin observaciones'}",
    ]
    archivo = guardar_archivo(sesion, f"dictamen-tecnico-{expediente.folio}.pdf", construir_pdf(lineas, [(nombre, "Técnico dictaminador")]))
    dictamen.archivo_id = archivo.id
    exp.agregar_documento(sesion, expediente, archivo.id, "dictamen_tecnico", "Dictamen técnico")
    exp.minuta_de_paso(sesion, expediente, "Dictamen técnico", "dictamen_tecnico", [
        f"Resultado: {'PROCEDE' if dictamen.resultado == 'procede' else 'NO PROCEDE'}.",
        f"Fundamento: {dictamen.fundamento}" if fundamento_manual_activo()
        else f"Observaciones: {dictamen.observaciones or 'Sin observaciones'}"], _nombre(usuario))
    expediente.estado = "dictaminado"
    # D14: un dictamen técnico «no procede» cierra la solicitud como no procedente.
    solicitud.estado = "dictaminada" if dictamen.resultado == "procede" else "no_procedente"
    # SAH: el monto depende de la cuenca, así que se conoce hasta este dictamen y la priorización lo necesita.
    if solicitud.programa.clave == programas.SAH and dictamen.resultado == "procede":
        sesion.flush()
        solicitud.monto_solicitado = calculo.monto_para_solicitud(sesion, solicitud)
    registrar(sesion, accion="dictamen_tecnico_emitido", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=dictamen.resultado, usuario_id=usuario.id)
    return dictamen
