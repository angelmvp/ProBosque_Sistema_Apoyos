"""HU-12: dictamen jurídico (Unidad Jurídica). Binario: procedente o no procedente, con motivo."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos
from app.nucleo.tiempo import ZONA
from app.servicios.archivos.almacenamiento import guardar_archivo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.juridico.modelos import DictamenJuridico, PersonaIncumplida
from app.servicios.priorizacion import puntaje
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.fundamento import fundamento_legal, fundamento_manual_activo
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

AVISO_PROFEPA = ("Una sanción PROFEPA no impide participar: la solicitud sigue en el proceso con "
                 "15 puntos menos en la priorización.")
IMPEDIMENTOS = {
    "en_listado_incumplidos": "La persona está en el listado de incumplidos de PROBOSQUE",
    "tiene_adeudo": "La persona tiene adeudo con PROBOSQUE",
    "litigio_predio": "El predio tiene litigio o conflicto",
    "documentos_sin_validez": "Los documentos legales no tienen validez",
}
RESULTADOS = {"procedente", "no_procedente"}
# Mockup HU12 (pedido del equipo): acreditaciones en positivo y los documentos del expediente que las sustentan.
ACREDITACIONES = {
    "acredita_propiedad": "Acreditación de propiedad o posesión vigente",
    "identidad_coincide": "Identidad del solicitante coincide con la documentación",
    "representacion_acreditada": "Representación legal acreditada (persona moral, ejido o comunidad)",
    "sin_controversia": "Sin controversia registrada sobre el predio",
}
DOCUMENTOS_DE = {
    "identidad_coincide": ("identificacion", "curp"),
    "acredita_propiedad": ("propiedad", "acta_incorporacion"),
    "representacion_acreditada": ("acta_representacion", "constitucion", "representacion_legal"),
}


def obtener(sesion: Session, solicitud_id: int) -> DictamenJuridico | None:
    return sesion.scalar(select(DictamenJuridico).where(DictamenJuridico.solicitud_id == solicitud_id))


def pendientes(sesion: Session) -> list[Solicitud]:
    """HU-12-CA-3: la bandeja solo muestra solicitudes `dictaminada`."""
    return list(sesion.scalars(select(Solicitud).where(Solicitud.estado == "dictaminada")
                               .order_by(Solicitud.id)))


def emitidos(sesion: Session) -> list[DictamenJuridico]:
    """Dictámenes jurídicos ya emitidos, del más reciente al más antiguo (pedido del equipo)."""
    return list(sesion.scalars(select(DictamenJuridico).where(DictamenJuridico.estado == "emitido")
                               .order_by(DictamenJuridico.emitido_en.desc())))


def identificadores(solicitud: Solicitud) -> set[str]:
    """CURP (y RFC, si se capturó) de la persona solicitante, en mayúsculas."""
    valores = [(solicitud.datos_502 or {}).get("curp"), (solicitud.datos_502 or {}).get("rfc")]
    personas = (solicitud.datos_501 or {}).get("personas")
    if isinstance(personas, dict):
        for persona in personas.values():
            if isinstance(persona, dict):
                valores += [persona.get("curp"), persona.get("rfc")]
    return {str(v).strip().upper() for v in valores if v and str(v).strip()}


def coincidencias(sesion: Session, solicitud: Solicitud) -> list[PersonaIncumplida]:
    ids = identificadores(solicitud)
    if not ids:
        return []
    return list(sesion.scalars(select(PersonaIncumplida).where(
        PersonaIncumplida.vigente.is_(True), PersonaIncumplida.identificador.in_(ids))
        .order_by(PersonaIncumplida.id)))


def marcas_de_oficio(sesion: Session, solicitud: Solicitud) -> dict:
    """HU-12-CA-5: se precargan desde el catálogo de incumplidos; el jurista puede corregirlas."""
    encontradas = coincidencias(sesion, solicitud)
    return {"en_listado_incumplidos": bool(encontradas),
            "tiene_adeudo": any(p.tipo == "adeudo" for p in encontradas)}


def _tecnico_previo(sesion: Session, solicitud: Solicitud) -> str:
    """Resultado del dictamen técnico emitido (mockup HU-12: «Dictamen técnico previo»)."""
    from app.servicios.seguimiento.modelos import DictamenTecnico
    dictamen = sesion.scalar(select(DictamenTecnico).where(DictamenTecnico.solicitud_id == solicitud.id,
                                                           DictamenTecnico.estado == "emitido"))
    return dictamen.resultado if dictamen else ""


def documentos_legales(sesion: Session, solicitud: Solicitud) -> list[dict]:
    """Documentos legales del expediente (los que aplican o que la persona subió), con su acreditación."""
    from app.servicios.requisitos.servicio import checklist
    datos = solicitud.datos_501 or {}
    criterio = {clave: c for c, claves in DOCUMENTOS_DE.items() for clave in claves}
    return [{"clave": d["clave"], "numero": d["numero"], "nombre": d["nombre"], "criterio": criterio[d["clave"]],
             "aplica": d["aplica"], "archivo_id": d["archivo_id"], "archivo_nombre": d["archivo_nombre"],
             "url_archivo": (f"/api/juridico/solicitudes/{solicitud.id}/documentos/{d['clave']}/archivo"
                             if d["archivo_id"] else None)}
            for d in checklist(sesion, solicitud.id, solicitud.programa.clave, datos.get("tipo_persona", ""), datos)
            if d["clave"] in criterio and (d["aplica"] or d["archivo_id"])]


def acreditaciones_aplicables(sesion: Session, solicitud: Solicitud) -> dict[str, bool]:
    """La representación legal solo aplica si la solicitud tiene alguno de sus documentos."""
    docs = documentos_legales(sesion, solicitud)
    return {c: c != "representacion_acreditada" or any(d["criterio"] == c for d in docs) for c in ACREDITACIONES}


def contexto(sesion: Session, solicitud: Solicitud) -> dict:
    return {
        "acreditaciones": ACREDITACIONES,
        "acreditaciones_aplican": acreditaciones_aplicables(sesion, solicitud),
        "documentos_legales": documentos_legales(sesion, solicitud),
        "dictamen_tecnico_previo": _tecnico_previo(sesion, solicitud),
        "marcas_de_oficio": marcas_de_oficio(sesion, solicitud),
        "coincidencias": [{"nombre": p.nombre, "tipo": p.tipo, "motivo": p.motivo,
                           "identificador": p.identificador} for p in coincidencias(sesion, solicitud)],
        "aviso_profepa": AVISO_PROFEPA,
        "impedimentos": IMPEDIMENTOS,
        "fundamento_manual_activo": fundamento_manual_activo(),
        "fundamento_legal": fundamento_legal(solicitud.programa.clave, solicitud.programa.nombre),
    }


def a_dict(dictamen: DictamenJuridico | None) -> dict | None:
    if dictamen is None:
        return None
    return {"id": dictamen.id, "solicitud_id": dictamen.solicitud_id, "estado": dictamen.estado,
            "resultado": dictamen.resultado, "motivo": dictamen.motivo,
            "en_listado_incumplidos": dictamen.en_listado_incumplidos, "tiene_adeudo": dictamen.tiene_adeudo,
            "litigio_predio": dictamen.litigio_predio,
            "documentos_sin_validez": dictamen.documentos_sin_validez,
            "sancion_profepa": dictamen.sancion_profepa, "observaciones": dictamen.observaciones,
            **{c: getattr(dictamen, c) for c in ACREDITACIONES},
            "emitido_en": dictamen.emitido_en, "archivo_id": dictamen.archivo_id,
            "aviso_profepa": AVISO_PROFEPA if dictamen.sancion_profepa else ""}


def sugerido(sesion: Session, solicitud: Solicitud) -> dict:
    """Lo que se muestra al abrir una solicitud sin dictamen guardado (sin crear el registro)."""
    marcas = marcas_de_oficio(sesion, solicitud)
    return {"id": None, "solicitud_id": solicitud.id, "estado": "sin_dictamen", "resultado": "", "motivo": "",
            **marcas, **{c: False for c in ACREDITACIONES}, "litigio_predio": False, "documentos_sin_validez": False, "sancion_profepa": False,
            "observaciones": "", "emitido_en": None, "archivo_id": None, "aviso_profepa": ""}


def _exigir_dictaminable(solicitud: Solicitud, dictamen: DictamenJuridico | None) -> None:
    if dictamen is not None and dictamen.estado == "emitido":
        raise Conflicto("El dictamen jurídico ya fue emitido y no se puede modificar.")
    if solicitud.estado != "dictaminada":
        raise Conflicto("Solo se dictamina jurídicamente una solicitud con dictamen técnico favorable.")


def _aplicar(dictamen: DictamenJuridico, datos: dict) -> None:
    for campo in ("en_listado_incumplidos", "tiene_adeudo", "litigio_predio", "documentos_sin_validez",
                  "sancion_profepa", *ACREDITACIONES):
        setattr(dictamen, campo, bool(datos.get(campo)))
    resultado = (datos.get("resultado") or "").strip()
    if resultado not in RESULTADOS | {""}:
        raise DatosInvalidos("El resultado debe ser «procedente» o «no_procedente».")
    dictamen.resultado = resultado
    dictamen.motivo = (datos.get("motivo") or "").strip()
    dictamen.observaciones = (datos.get("observaciones") or "").strip()


def guardar_borrador(sesion: Session, solicitud: Solicitud, usuario: Usuario, datos: dict) -> DictamenJuridico:
    dictamen = obtener(sesion, solicitud.id)
    _exigir_dictaminable(solicitud, dictamen)
    if dictamen is None:
        dictamen = DictamenJuridico(solicitud_id=solicitud.id, elaborado_por_id=usuario.id)
        sesion.add(dictamen)
    _aplicar(dictamen, datos)
    dictamen.elaborado_por_id = usuario.id
    sesion.flush()
    return dictamen


def impedimentos_de(dictamen: DictamenJuridico) -> list[str]:
    return [texto for campo, texto in IMPEDIMENTOS.items() if getattr(dictamen, campo)]


def emitir(sesion: Session, solicitud: Solicitud, usuario: Usuario, datos: dict) -> DictamenJuridico:
    """Emite el dictamen. Con algún impedimento el resultado es no procedente y no se puede emitir
    `procedente` (misma lógica que `recibe_otro_pago_ambiental` en HU-11). La sanción PROFEPA no cambia
    el resultado."""
    dictamen = guardar_borrador(sesion, solicitud, usuario, datos)
    errores = []
    # Sin fundamento manual, el texto son observaciones: solo se exigen para explicar un «no procede».
    if not dictamen.motivo and (fundamento_manual_activo() or (
            dictamen.resultado == "no_procedente" and not impedimentos_de(dictamen))):
        errores.append({"campo": "motivo", "mensaje": "El motivo o fundamento es obligatorio."
                        if fundamento_manual_activo() else "Explica en observaciones por qué no procede."})
    oficio = marcas_de_oficio(sesion, solicitud)
    quitadas = [c for c, valor in oficio.items() if valor and not getattr(dictamen, c)]
    if quitadas and not dictamen.observaciones:
        errores.append({"campo": "observaciones", "mensaje":
                        "Explica por qué corriges la marca que el sistema precargó del catálogo de incumplidos."})
    impedimentos = impedimentos_de(dictamen)
    if impedimentos:
        dictamen.resultado = "no_procedente"
    elif dictamen.resultado not in RESULTADOS:
        errores.append({"campo": "resultado", "mensaje": "Elige el resultado del dictamen."})
    elif dictamen.resultado == "procedente":
        aplican = acreditaciones_aplicables(sesion, solicitud)
        faltan = [ACREDITACIONES[c] for c, aplica in aplican.items() if aplica and not getattr(dictamen, c)]
        if faltan:
            errores.append({"campo": "acreditaciones", "mensaje":
                            "Para que proceda deben estar acreditados: " + "; ".join(faltan) + "."})
    if errores:
        raise DatosInvalidos("No se puede emitir el dictamen jurídico.", errores)
    dictamen.estado = "emitido"
    dictamen.emitido_en = datetime.now(ZONA)
    expediente = exp.de_solicitud(sesion, solicitud)
    nombre = " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))
    marca = lambda ok: "Sí" if ok else "No"  # noqa: E731
    aplican = acreditaciones_aplicables(sesion, solicitud)
    favorable = dictamen.resultado == "procedente"
    lineas = [
        "PROBOSQUE - DICTAMEN JURÍDICO",
        f"Folio: {expediente.folio}    Programa: {solicitud.programa.nombre}",
        f"Fecha de emisión: {dictamen.emitido_en.astimezone(ZONA).strftime('%d/%m/%Y %H:%M')}    "
        f"Unidad Jurídica: {nombre}",
        *[f"{texto}: {marca(getattr(dictamen, campo)) if aplican.get(campo, True) else 'No aplica'}"
          for campo, texto in ACREDITACIONES.items()],
        *[f"{texto}: {marca(getattr(dictamen, campo))}" for campo, texto in IMPEDIMENTOS.items()],
        f"Sanción PROFEPA: {marca(dictamen.sancion_profepa)}",
        *([AVISO_PROFEPA] if dictamen.sancion_profepa else []),
        f"RESULTADO: {'PROCEDENTE' if favorable else 'NO PROCEDENTE'}",
        f"Fundamento legal: {fundamento_legal(solicitud.programa.clave, solicitud.programa.nombre)}",
        *([f"Motivo: {dictamen.motivo}",
           f"Observaciones: {dictamen.observaciones or 'Sin observaciones'}"] if fundamento_manual_activo() else
          [f"Observaciones: {dictamen.motivo or 'Sin observaciones'}",
           *([f"Corrección de la marca precargada: {dictamen.observaciones}"] if dictamen.observaciones else [])]),
    ]
    archivo = guardar_archivo(sesion, f"dictamen-juridico-{expediente.folio}.pdf", construir_pdf(lineas, [(nombre, "Unidad Jurídica · Dictaminó")]))
    dictamen.archivo_id = archivo.id
    exp.agregar_documento(sesion, expediente, archivo.id, "dictamen_juridico", "Dictamen jurídico")
    detalle = ([f"{'Motivo' if fundamento_manual_activo() else 'Observaciones'}: {dictamen.motivo}"]
               if dictamen.motivo else [])
    exp.minuta_de_paso(sesion, expediente, "Dictamen jurídico", "dictamen_juridico", [
        f"Resultado: {'PROCEDENTE' if favorable else 'NO PROCEDENTE'}.", *detalle], nombre)
    solicitud.estado = "factible" if favorable else "no_procedente"
    registrar(sesion, accion="dictamen_juridico_emitido", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=dictamen.resultado, usuario_id=usuario.id)
    cuerpo = [f"Folio {expediente.folio}: su solicitud tuvo dictamen jurídico "
              f"{'procedente; continúa en el proceso' if favorable else 'no procedente'}.",
              *detalle, *([] if favorable else impedimentos)]
    if dictamen.sancion_profepa:
        cuerpo.append(AVISO_PROFEPA)
    correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="dictamen_juridico",
                  asunto=f"Dictamen jurídico de su solicitud {expediente.folio}", cuerpo="\n".join(cuerpo),
                  solicitud_id=solicitud.id)
    if favorable:  # HU-13: el puntaje se calcula al quedar factible
        try:
            puntaje.calcular(sesion, solicitud, usuario)
        except Conflicto:  # propuesta ya enviada al comité: el dictamen igual se emite
            pass
    return dictamen
