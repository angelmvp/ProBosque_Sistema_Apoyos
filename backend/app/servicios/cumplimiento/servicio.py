"""HU-20 (informe final, solo CC) y HU-21 (verificación en campo y minuta)."""
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios import programas
from app.servicios.archivos.almacenamiento import guardar_archivo, guardar_pdf
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre.guardia import exigir_abierta
from app.servicios.contratos.modelos import Contrato
from app.servicios.cumplimiento.modelos import InformeFinal, VerificacionCumplimiento, VisitaCumplimiento
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.modelos import Notificacion
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf
from app.servicios.solicitudes.resumen import (
    dinero, exigir_region, folio_de, nombre_de, notificar_rol, obtener_solicitud,
)

CC = "capturando_carbono"
# Porcentaje mínimo de cumplimiento por programa. Por confirmar con el área (CC es ficticio).
# HU-20: evidencia fotográfica del informe, de 1 a 3 fotos (mockup HU20: Foto 1, Foto 2 y Foto 3; pedido del equipo).
MAX_EVIDENCIAS_INFORME = 3
EXTENSIONES_FOTO = (".jpg", ".jpeg", ".png")
MINIMOS = {"restauracion_hidrologico_forestal": Decimal("70"), "plantaciones_sustentables": Decimal("100"),
           CC: Decimal("70"),
           # Las reglas de SAH no fijan porcentaje: 70 es provisional, por confirmar. En MFS el entregable vale 100.
           programas.SAH: Decimal("70"), programas.MFS: Decimal("100")}
# Programas que entregan informe final antes de la verificación.
CON_INFORME = (CC, programas.SAH)


def informe_de(sesion: Session, solicitud_id: int) -> InformeFinal | None:
    return sesion.scalar(select(InformeFinal).where(InformeFinal.solicitud_id == solicitud_id))


def _contrato_firmado(sesion: Session, solicitud_id: int) -> Contrato:
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud_id))
    if contrato is None or contrato.estado != "firmado":
        raise Conflicto("La solicitud no tiene contrato firmado.")
    return contrato


def entregar_informe(sesion: Session, solicitud_id: int, usuario: Usuario, informe: tuple[str, bytes],
                     evidencias: list[tuple[str, bytes]], hoy: date | None = None) -> InformeFinal:
    """HU-20: informe PDF (FO-PB-509-A) con al menos una evidencia. Fuera de plazo se acepta, como extemporáneo."""
    solicitud = solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    exigir_abierta(sesion, solicitud)
    if solicitud.programa.clave not in CON_INFORME:
        raise Conflicto("El informe final solo aplica a Capturando Carbono y Servicios Ambientales "
                        "Hidrológicos.")  # HU-20-CA-3
    if solicitud.estado != "contratada":
        raise Conflicto("El informe final se entrega con el contrato vigente (solicitud contratada).")
    contrato = _contrato_firmado(sesion, solicitud_id)
    if informe_de(sesion, solicitud_id) is not None:
        raise Conflicto("El informe final ya fue entregado.")
    if not evidencias:
        raise DatosInvalidos("Agrega al menos una evidencia.",
                             [{"campo": "evidencias", "mensaje": "El informe necesita al menos una evidencia."}])
    if len(evidencias) > MAX_EVIDENCIAS_INFORME:
        raise DatosInvalidos(f"Agrega como máximo {MAX_EVIDENCIAS_INFORME} fotos.",
                             [{"campo": "evidencias", "mensaje": f"Máximo {MAX_EVIDENCIAS_INFORME} fotos."}])
    if any(not (nombre or "").lower().endswith(EXTENSIONES_FOTO) for nombre, _ in evidencias):
        raise DatosInvalidos("La evidencia fotográfica debe ser JPG o PNG.",
                             [{"campo": "evidencias", "mensaje": "Solo fotos JPG o PNG."}])
    archivo = guardar_pdf(sesion, informe[0] or "informe-final.pdf", informe[1])
    ids = [guardar_archivo(sesion, nombre or "evidencia", contenido).id for nombre, contenido in evidencias]
    registro = InformeFinal(solicitud_id=solicitud_id, archivo_id=archivo.id, evidencias=ids,
                            entregado_en=datetime.now(ZONA),
                            extemporaneo=(hoy or fecha_hoy()) > contrato.fecha_fin)
    sesion.add(registro)
    expediente = exp.de_solicitud(sesion, solicitud)
    exp.agregar_documento(sesion, expediente, archivo.id, "informe_final", "Informe final")
    for evidencia in ids:
        exp.agregar_documento(sesion, expediente, evidencia, "evidencia_informe", "Evidencia del informe final")
    registrar(sesion, accion="informe_final_entregado", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              detalle="extemporáneo" if registro.extemporaneo else "en tiempo", usuario_id=usuario.id)
    sesion.flush()
    return registro


def informe_dict(sesion: Session, solicitud_id: int) -> dict:
    informe = informe_de(sesion, solicitud_id)
    if informe is None:
        raise NoEncontrado("Todavía no se entregó el informe final.")
    fotos = [sesion.get(Archivo, archivo_id) for archivo_id in informe.evidencias]
    return {"solicitud_id": solicitud_id, "entregado_en": informe.entregado_en,
            "extemporaneo": informe.extemporaneo, "evidencias": len(informe.evidencias),
            "archivo_id": informe.archivo_id,
            "fotos": [{"id": a.id, "nombre": a.nombre_original, "tipo_mime": a.tipo_mime} for a in fotos if a is not None]}


def informe_para_verificar(sesion: Session, solicitud_id: int) -> dict | None:
    """HU-20/HU-21: lo que la Delegación revisa del informe de actividades (PDF y evidencias) antes de verificar."""
    informe = informe_de(sesion, solicitud_id)
    if informe is None:
        return None
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud_id))
    evidencias = [sesion.get(Archivo, archivo_id) for archivo_id in informe.evidencias]
    return {"entregado_en": informe.entregado_en, "extemporaneo": informe.extemporaneo,
            "periodo_hasta": contrato.fecha_fin if contrato else None,
            "actividades": contrato.actividades if contrato else "",
            "archivo_id": informe.archivo_id,
            "evidencias": [{"id": a.id, "nombre": a.nombre_original, "tipo_mime": a.tipo_mime}
                           for a in evidencias if a is not None]}


def archivo_del_informe(sesion: Session, solicitud_id: int, archivo_id: int) -> Archivo:
    """Solo sirve el PDF del informe o una de sus evidencias, nunca otro archivo."""
    informe = informe_de(sesion, solicitud_id)
    if informe is None or (archivo_id != informe.archivo_id and archivo_id not in informe.evidencias):
        raise NoEncontrado("El archivo no pertenece al informe de esta solicitud.")
    archivo = sesion.get(Archivo, archivo_id)
    if archivo is None:
        raise NoEncontrado("El archivo no existe.")
    return archivo


def visita_de(sesion: Session, solicitud_id: int) -> VisitaCumplimiento | None:
    return sesion.scalar(select(VisitaCumplimiento).where(
        VisitaCumplimiento.solicitud_id == solicitud_id).order_by(VisitaCumplimiento.id.desc()))


def archivo_de_la_visita(sesion: Session, solicitud_id: int, archivo_id: int) -> Archivo:
    """Solo sirve una foto de la visita de la solicitud, nunca otro archivo."""
    visita = visita_de(sesion, solicitud_id)
    archivo = sesion.get(Archivo, archivo_id) if visita is not None and archivo_id in (visita.evidencias or []) else None
    if archivo is None:
        raise NoEncontrado("El archivo no pertenece a la visita de esta solicitud.")
    return archivo


def visita_dict(visita: VisitaCumplimiento | None, sesion: Session | None = None) -> dict | None:
    if visita is None:
        return None
    fotos = [sesion.get(Archivo, i) for i in (visita.evidencias or [])] if sesion is not None else []
    return {"fotos": [{"id": a.id, "nombre": a.nombre_original, "tipo_mime": a.tipo_mime} for a in fotos if a],
            "id": visita.id, "solicitud_id": visita.solicitud_id,
            "porcentaje_cumplimiento": dinero(visita.porcentaje_cumplimiento), "observaciones": visita.observaciones,
            "evidencias": len(visita.evidencias or []), "visitada_en": visita.visitada_en,
            "tiene_acuse": bool(visita.acuse_archivo_id)}


def registrar_visita(sesion: Session, solicitud_id: int, usuario: Usuario, porcentaje, observaciones: str = "",
                     evidencias: list[tuple[str, bytes]] | None = None) -> VisitaCumplimiento:
    """Etapa 1 de HU-21: el técnico de campo captura su reporte y la evidencia. No resuelve nada."""
    solicitud = obtener_solicitud(sesion, solicitud_id)
    exigir_region(usuario, solicitud)
    exigir_abierta(sesion, solicitud)
    if solicitud.estado != "contratada":
        raise Conflicto("Solo se visita una solicitud con contrato firmado (contratada).")
    if solicitud.programa.clave == programas.MFS:
        raise Conflicto("En Manejo Forestal Sustentable no hay visita de verificación: la Delegación revisa el "
                        "entregable.")
    if solicitud.programa.clave in CON_INFORME and informe_de(sesion, solicitud_id) is None:
        raise Conflicto("Se visita después de entregar el informe final.")
    try:
        valor = Decimal(str(porcentaje))
    except InvalidOperation:
        valor = None
    if valor is None or not (Decimal("0") <= valor <= Decimal("100")):
        raise DatosInvalidos("El porcentaje de cumplimiento no es válido.",
                             [{"campo": "porcentaje_cumplimiento", "mensaje": "Captura un porcentaje de 0 a 100."}])
    evidencias = evidencias or []
    if len(evidencias) > MAX_EVIDENCIAS_INFORME:
        raise DatosInvalidos(f"Agrega como máximo {MAX_EVIDENCIAS_INFORME} fotos.",
                             [{"campo": "evidencias", "mensaje": f"Máximo {MAX_EVIDENCIAS_INFORME} fotos."}])
    if any(not (nombre or "").lower().endswith(EXTENSIONES_FOTO) for nombre, _ in evidencias):
        raise DatosInvalidos("La evidencia fotográfica debe ser JPG o PNG.",
                             [{"campo": "evidencias", "mensaje": "Solo fotos JPG o PNG."}])
    folio = folio_de(sesion, solicitud_id)
    ahora = datetime.now(ZONA)
    ids = []
    for n, (nombre, contenido) in enumerate(evidencias or [], start=1):
        ids.append(guardar_archivo(sesion, nombre or f"evidencia-{n}", contenido).id)
    acuse = guardar_pdf(sesion, f"acuse-visita-{folio}.pdf", construir_pdf([
        "PROBOSQUE - ACUSE DE VISITA DE VERIFICACIÓN (documento de demostración)",
        f"Folio de la solicitud: {folio}", f"Programa: {solicitud.programa.nombre}",
        f"Persona beneficiaria: {nombre_de(solicitud)}",
        f"Cumplimiento reportado por el técnico: {valor}%",
        f"Observaciones: {(observaciones or '').strip() or 'Sin observaciones'}",
        f"Evidencias adjuntas: {len(ids)}", f"Fecha de la visita: {ahora.strftime('%d/%m/%Y %H:%M')}"],
        [(_persona(usuario), "Técnico de campo")]))
    expediente = exp.de_solicitud(sesion, solicitud)
    exp.agregar_documento(sesion, expediente, acuse.id, "acuse_visita", "Acuse de la visita de verificación")
    for evidencia in ids:
        exp.agregar_documento(sesion, expediente, evidencia, "evidencia_visita_verificacion",
                              "Evidencia de la visita de verificación")
    visita = VisitaCumplimiento(solicitud_id=solicitud_id, porcentaje_cumplimiento=valor,
                                observaciones=(observaciones or "").strip(), evidencias=ids,
                                acuse_archivo_id=acuse.id, tecnico_id=usuario.id, visitada_en=ahora)
    sesion.add(visita)
    registrar(sesion, accion="visita_cumplimiento", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              usuario_id=usuario.id)
    notificar_rol(sesion, "delegacion_regional", tipo="visita_cumplimiento", solicitud_id=solicitud_id,
                  asunto=f"Visita de verificación registrada: {folio}",
                  cuerpo=f"Folio {folio}: el técnico de campo registró su visita. Falta la resolución de la Delegación.")
    sesion.flush()
    return visita


def _persona(usuario: Usuario) -> str:
    return " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))


def verificar(sesion: Session, solicitud_id: int, usuario: Usuario, porcentaje=None, observaciones: str = "") -> VerificacionCumplimiento:
    """HU-21, etapa 2: la Delegación consulta la visita del técnico y emite su resolución. Cumple si el porcentaje
    alcanza el mínimo del programa; en ambos casos se emite la minuta. Sin porcentaje propio se usa el de la visita."""
    solicitud = obtener_solicitud(sesion, solicitud_id)
    exigir_region(usuario, solicitud)
    exigir_abierta(sesion, solicitud)
    if solicitud.estado != "contratada":
        raise Conflicto("Solo se verifica una solicitud con contrato firmado (contratada).")
    clave = solicitud.programa.clave
    if clave == programas.MFS:
        raise Conflicto("En Manejo Forestal Sustentable no se verifica en campo: acepta o devuelve el entregable.")
    if clave in CON_INFORME and informe_de(sesion, solicitud_id) is None:
        raise Conflicto("Se verifica después de entregar el informe final.")
    visita = visita_de(sesion, solicitud_id)
    if visita is None:
        raise Conflicto("El técnico de campo todavía no registra su visita; la Delegación resuelve con ese reporte.")
    if porcentaje is None or str(porcentaje).strip() == "":
        porcentaje = visita.porcentaje_cumplimiento
    try:
        valor = Decimal(str(porcentaje))
    except InvalidOperation:
        valor = None
    if valor is None or not (Decimal("0") <= valor <= Decimal("100")):
        raise DatosInvalidos("El porcentaje de cumplimiento no es válido.",
                             [{"campo": "porcentaje_cumplimiento", "mensaje": "Captura un porcentaje de 0 a 100."}])
    minimo = MINIMOS[clave]
    cumple = valor >= minimo
    folio = folio_de(sesion, solicitud_id)
    ahora = datetime.now(ZONA)
    lineas = ["PROBOSQUE - MINUTA DE VERIFICACIÓN EN CAMPO (documento de demostración)",
              f"Folio de la solicitud: {folio}", f"Programa: {solicitud.programa.nombre}",
              f"Persona beneficiaria: {nombre_de(solicitud)}",
              f"Cumplimiento verificado: {valor}%    Mínimo requerido: {minimo}%",
              f"Resultado: {'CUMPLE' if cumple else 'NO CUMPLE'}",
              f"Reporte del técnico de campo: {visita.porcentaje_cumplimiento}% - {visita.observaciones or 'Sin observaciones'}",
              f"Resolución de la Delegación: {observaciones or 'Sin observaciones'}",
              f"Evidencias de la visita: {len(visita.evidencias or [])}",
              f"Fecha: {ahora.strftime('%d/%m/%Y %H:%M')}"]
    minuta = guardar_pdf(sesion, f"minuta-verificacion-{folio}.pdf", construir_pdf(lineas, [
        (_persona(usuario), "Delegación Regional Forestal · Resolvió"),
        (_persona(sesion.get(Usuario, visita.tecnico_id)), "Técnico de campo · Visitó")]))
    exp.agregar_documento(sesion, exp.de_solicitud(sesion, solicitud), minuta.id, "minuta_verificacion",
                          "Minuta de la verificación en campo")
    verificacion = VerificacionCumplimiento(
        solicitud_id=solicitud_id, porcentaje_cumplimiento=valor, minimo_requerido=minimo,
        observaciones=(observaciones or "").strip(), evidencias=list(visita.evidencias or []), cumple=cumple, minuta_archivo_id=minuta.id,
        pago_solicitado_en=ahora if cumple else None, verificada_por_id=usuario.id, verificada_en=ahora)
    sesion.add(verificacion)
    if cumple:
        solicitud.estado = "verificada"
        for rol in ("direccion_general", "direccion_restauracion", "finanzas"):
            notificar_rol(sesion, rol, tipo="verificacion_favorable", solicitud_id=solicitud_id,
                          asunto=f"Verificación favorable: {folio}",
                          cuerpo=f"Folio {folio}: cumplió ({valor}%). Ya se puede solicitar el pago final.")
    else:
        solicitud.estado = "posible_incumplimiento"
        notificar_rol(sesion, "unidad_juridica", tipo="posible_incumplimiento", solicitud_id=solicitud_id,
                      asunto=f"Posible incumplimiento: {folio}",
                      cuerpo=f"Folio {folio}: cumplimiento de {valor}% frente al mínimo de {minimo}%.")
    correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="verificacion", solicitud_id=solicitud_id,
                  asunto=f"Resultado de la verificación de su solicitud {folio}",
                  cuerpo=f"Folio {folio}: cumplimiento {valor}% ({'cumple' if cumple else 'no cumple'}).")
    registrar(sesion, accion="verificacion_cumplimiento", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              detalle="cumple" if cumple else "no cumple", usuario_id=usuario.id)
    sesion.flush()
    return verificacion


def verificacion_de(sesion: Session, solicitud_id: int) -> VerificacionCumplimiento | None:
    return sesion.scalar(select(VerificacionCumplimiento).where(
        VerificacionCumplimiento.solicitud_id == solicitud_id).order_by(VerificacionCumplimiento.id.desc()))


def verificacion_dict(verificacion: VerificacionCumplimiento) -> dict:
    return {"id": verificacion.id, "solicitud_id": verificacion.solicitud_id,
            "porcentaje_cumplimiento": dinero(verificacion.porcentaje_cumplimiento),
            "minimo_requerido": dinero(verificacion.minimo_requerido), "cumple": verificacion.cumple,
            "observaciones": verificacion.observaciones, "verificada_en": verificacion.verificada_en,
            "pago_solicitado": verificacion.pago_solicitado_en is not None,
            "tiene_minuta": bool(verificacion.minuta_archivo_id)}


def minuta_archivo_id(sesion: Session, solicitud_id: int) -> int:
    verificacion = verificacion_de(sesion, solicitud_id)
    if verificacion is None or not verificacion.minuta_archivo_id:
        raise NoEncontrado("La solicitud todavía no tiene minuta.")
    return verificacion.minuta_archivo_id


def pendientes(sesion: Session, usuario: Usuario) -> list[dict]:
    """Solicitudes contratadas de la región; CC, SAH y MFS solo están listas si ya hay informe o entregable."""
    filas = []
    for solicitud in sesion.scalars(select(Solicitud).where(Solicitud.estado == "contratada").order_by(Solicitud.id)):
        if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
            continue
        requiere = solicitud.programa.clave in CON_INFORME + (programas.MFS,)
        tiene = informe_de(sesion, solicitud.id) is not None
        filas.append({"solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
                      "programa": solicitud.programa.nombre, "nombre": nombre_de(solicitud),
                      "minimo": dinero(MINIMOS[solicitud.programa.clave]), "requiere_informe": requiere,
                      "tiene_informe": tiene, "lista": (not requiere) or tiene})
    return filas


# ---------- HU-58: entregable de Manejo Forestal Sustentable ----------
TIPO_DEVOLUCION = "entregable_devuelto"


def _exigir_mfs(solicitud: Solicitud) -> programas.Modalidad:
    modalidad = programas.modalidad_de(solicitud.datos_501)
    if solicitud.programa.clave != programas.MFS or modalidad is None:
        raise Conflicto("Los entregables solo aplican a Manejo Forestal Sustentable.")
    return modalidad


def entregables_dict(sesion: Session, solicitud_id: int, usuario: Usuario) -> dict:
    solicitud = solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    modalidad = _exigir_mfs(solicitud)
    informe = informe_de(sesion, solicitud_id)
    verificacion = verificacion_de(sesion, solicitud_id)
    devolucion = sesion.scalar(select(Notificacion).where(
        Notificacion.solicitud_id == solicitud_id, Notificacion.tipo == TIPO_DEVOLUCION)
        .order_by(Notificacion.id.desc()))
    aceptado = verificacion is not None and verificacion.cumple
    return {
        "solicitud_id": solicitud_id, "folio": folio_de(sesion, solicitud_id),
        "modalidad": programas.numero_modalidad(solicitud.datos_501),
        "modalidades": [{"numero": n, "nombre": m.nombre} for n, m in programas.MODALIDADES_MFS.items()],
        "puede_adjuntar": informe is None and solicitud.estado == "contratada",
        "entregables": [{"nombre": programas.entregable_de(modalidad),
                         "estado": "aceptado" if aceptado else "recibido" if informe else "faltante",
                         "archivo_id": informe.archivo_id if informe else None}],
        "devolucion": devolucion.cuerpo if devolucion is not None and informe is None else "",
    }


def entregar_entregable(sesion: Session, solicitud_id: int, usuario: Usuario, modalidad_elegida: int,
                        archivo: tuple[str, bytes]) -> InformeFinal:
    """HU-58-CA-1: la bitácora queda registrada. CA-2: si no corresponde a la modalidad, se indica el correcto.
    Se guarda como informe final (sin fotos) para reutilizar la revisión y el segundo pago."""
    solicitud = solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    exigir_abierta(sesion, solicitud)
    modalidad = _exigir_mfs(solicitud)
    if modalidad_elegida != programas.numero_modalidad(solicitud.datos_501):
        mensaje = (f"Tu solicitud es de la modalidad «{modalidad.nombre}». Debes entregar: "
                   f"{programas.entregable_de(modalidad)}.")
        raise DatosInvalidos(mensaje, [{"campo": "modalidad", "mensaje": mensaje}])
    if solicitud.estado != "contratada":
        raise Conflicto("El entregable se envía con el contrato vigente (solicitud contratada).")
    contrato = _contrato_firmado(sesion, solicitud_id)
    if informe_de(sesion, solicitud_id) is not None:
        raise Conflicto("El entregable ya fue enviado.")
    guardado = guardar_pdf(sesion, archivo[0] or "bitacora.pdf", archivo[1])
    registro = InformeFinal(solicitud_id=solicitud_id, archivo_id=guardado.id, evidencias=[],
                            entregado_en=datetime.now(ZONA), extemporaneo=fecha_hoy() > contrato.fecha_fin)
    sesion.add(registro)
    exp.agregar_documento(sesion, exp.de_solicitud(sesion, solicitud), guardado.id, "informe_final",
                          "Entregable: bitácora o resolutivo")
    folio = folio_de(sesion, solicitud_id)
    notificar_rol(sesion, "delegacion_regional", tipo="entregable_recibido", solicitud_id=solicitud_id,
                  asunto=f"Entregable recibido: {folio}", cuerpo=f"Folio {folio}: revisa la bitácora o el resolutivo.")
    registrar(sesion, accion="entregable_enviado", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return registro


def resolver_entregable(sesion: Session, solicitud_id: int, usuario: Usuario, aceptar: bool,
                        observaciones: str = "") -> VerificacionCumplimiento | None:
    """La Delegación acepta el entregable (habilita el segundo pago) o lo devuelve con el motivo."""
    solicitud = obtener_solicitud(sesion, solicitud_id)
    exigir_region(usuario, solicitud)
    exigir_abierta(sesion, solicitud)
    modalidad = _exigir_mfs(solicitud)
    informe = informe_de(sesion, solicitud_id)
    if solicitud.estado != "contratada" or informe is None:
        raise Conflicto("No hay un entregable pendiente de revisión.")
    observaciones = (observaciones or "").strip()
    folio = folio_de(sesion, solicitud_id)
    if not aceptar:
        if not observaciones:
            raise DatosInvalidos("Escribe por qué se devuelve el entregable.",
                                 [{"campo": "observaciones", "mensaje": "El motivo es obligatorio."}])
        sesion.delete(informe)  # el archivo se queda en el expediente; la persona puede enviar otro
        correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo=TIPO_DEVOLUCION,
                      solicitud_id=solicitud_id, asunto=f"Su entregable de la solicitud {folio} fue devuelto",
                      cuerpo=f"Folio {folio}: {observaciones}")
        registrar(sesion, accion="entregable_devuelto", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
                  detalle=observaciones[:200], usuario_id=usuario.id)
        sesion.flush()
        return None
    ahora = datetime.now(ZONA)
    minuta = guardar_pdf(sesion, f"minuta-entregable-{folio}.pdf", construir_pdf([
        "PROBOSQUE - MINUTA DE ACEPTACIÓN DEL ENTREGABLE (documento de demostración)",
        f"Folio de la solicitud: {folio}", f"Programa: {solicitud.programa.nombre}",
        f"Persona beneficiaria: {nombre_de(solicitud)}", f"Modalidad: {modalidad.nombre}",
        f"Entregable: {programas.entregable_de(modalidad)}", "Resultado: ACEPTADO",
        f"Observaciones: {observaciones or 'Sin observaciones'}",
        f"Fecha: {ahora.strftime('%d/%m/%Y %H:%M')}"],
        [(_persona(usuario), "Delegación Regional Forestal · Aceptó")]))
    exp.agregar_documento(sesion, exp.de_solicitud(sesion, solicitud), minuta.id, "minuta_verificacion",
                          "Minuta de aceptación del entregable")
    verificacion = VerificacionCumplimiento(
        solicitud_id=solicitud_id, porcentaje_cumplimiento=Decimal("100"), minimo_requerido=MINIMOS[programas.MFS],
        observaciones=observaciones, evidencias=[], cumple=True, minuta_archivo_id=minuta.id,
        pago_solicitado_en=ahora, verificada_por_id=usuario.id, verificada_en=ahora)
    sesion.add(verificacion)
    solicitud.estado = "verificada"
    for rol in ("direccion_general", "direccion_restauracion", "finanzas"):
        notificar_rol(sesion, rol, tipo="verificacion_favorable", solicitud_id=solicitud_id,
                      asunto=f"Entregable aceptado: {folio}",
                      cuerpo=f"Folio {folio}: se aceptó el entregable. Ya se puede solicitar el pago final.")
    correo.enviar(sesion, destinatario=solicitud.solicitante.correo, tipo="verificacion", solicitud_id=solicitud_id,
                  asunto=f"Se aceptó el entregable de su solicitud {folio}",
                  cuerpo=f"Folio {folio}: su entregable fue aceptado.")
    registrar(sesion, accion="entregable_aceptado", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              usuario_id=usuario.id)
    sesion.flush()
    return verificacion
