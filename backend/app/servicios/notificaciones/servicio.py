"""Notificaciones en la interfaz: lo que a cada persona le toca hacer (interruptor NOTIFICACIONES_ACTIVAS).

No se guardan: se calculan del estado actual de cada trámite, así que un pendiente desaparece solo al
atenderlo y no hay nada que marcar ni que migrar. Solo lee: no vence plazos ni asigna visitas.
Cada regla se activa con el permiso que se necesita para actuar (consultar no genera pendientes).

Para agregar un pendiente: escribir una función `_algo(sesion, usuario)` que entregue `_pendiente(...)`
y sumarla a REGLAS con su permiso.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.servicios import programas
from app.servicios.apoyos import ministraciones
from app.servicios.apoyos.modelos import CalculoApoyo, Ministracion
from app.servicios.autenticacion import servicio as autenticacion
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.cierre import servicio as cierres
from app.servicios.comite import servicio as comites
from app.servicios.contratos.modelos import Contrato, CuentaBancaria
from app.servicios.cumplimiento import servicio as cumplimiento
from app.servicios.pagos import servicio as pagos
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.priorizacion import servicio as priorizaciones
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.resultados import servicio as resultados
from app.servicios.seguimiento import dictamenes, poligonos, visitas
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.resumen import folio_de, obtener_solicitud
from app.servicios.sustituciones import servicio as sustituciones


def _pendiente(clave: str, bloque: str, ruta: str, titulo: str, detalle: str) -> dict:
    """`clave` identifica el pendiente (para saber si ya se vio); `bloque` es el botón de «Mi inicio»."""
    return {"clave": clave, "bloque": bloque, "ruta": ruta, "titulo": titulo, "detalle": detalle}


def _nombre(sesion: Session, solicitud: Solicitud) -> str:
    folio = folio_de(sesion, solicitud.id) or solicitud.prefolio or f"Solicitud {solicitud.id}"
    return f"{folio} · {solicitud.programa.nombre}"


def _solicitudes(sesion: Session, usuario: Usuario, *estados: str) -> list[Solicitud]:
    """Solicitudes en esos estados; con región, solo las de la propia delegación."""
    consulta = select(Solicitud).where(Solicitud.estado.in_(estados)).order_by(Solicitud.id)
    if usuario.region_id is not None:
        consulta = consulta.where(Solicitud.region_id == usuario.region_id)
    return list(sesion.scalars(consulta))


def _contratos(sesion: Session, usuario: Usuario, estado: str):
    for contrato in sesion.scalars(select(Contrato).where(Contrato.estado == estado).order_by(Contrato.id)):
        solicitud = obtener_solicitud(sesion, contrato.solicitud_id)
        if usuario.region_id is None or solicitud.region_id == usuario.region_id:
            yield contrato, solicitud


# ---- Persona solicitante ----
def _mis_solicitudes(sesion: Session, usuario: Usuario):
    propias = sesion.scalars(select(Solicitud).where(Solicitud.solicitante_id == usuario.id)
                             .order_by(Solicitud.id))
    for s in propias:
        base, detalle = f"/solicitudes/{s.id}", _nombre(sesion, s)
        contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == s.id))
        if s.estado == "borrador":
            yield _pendiente(f"borrador:{s.id}", "mis_solicitudes", f"{base}/paso/1",
                             "Termina y envía tu solicitud", detalle)
        elif s.estado == "con_faltantes":
            yield _pendiente(f"faltantes:{s.id}", "mis_solicitudes", f"{base}/confirmacion",
                             "Repón tus documentos faltantes", detalle)
        if contrato is None:
            continue
        if contrato.estado == "liberado":
            yield _pendiente(f"firmar:{contrato.id}", "mis_solicitudes", f"{base}/contrato",
                             "Firma tu contrato", detalle)
        if contrato.estado != "firmado":
            continue
        for sp in sesion.scalars(select(SolicitudPago).join(Pago, Pago.solicitud_pago_id == SolicitudPago.id)
                                 .where(SolicitudPago.solicitud_id == s.id, Pago.recepcion_confirmada_en.is_(None))
                                 .order_by(SolicitudPago.id)):
            yield _pendiente(f"recepcion-pago:{sp.id}", "mis_solicitudes", f"/mis-pagos?solicitud={s.id}",
                             "Confirma que recibiste tu pago", detalle)
        cuenta = sesion.scalar(select(CuentaBancaria.id).where(CuentaBancaria.solicitud_id == s.id))
        if cuenta is None and s.estado in ("contratada", "verificada"):
            yield _pendiente(f"clabe:{s.id}", "mis_solicitudes", f"{base}/datos-bancarios",
                             "Registra tu CLABE para recibir el apoyo", detalle)
        if (s.estado == "contratada" and s.programa.clave == programas.MFS
                and cumplimiento.informe_de(sesion, s.id) is None):
            yield _pendiente(f"entregable:{s.id}", "mis_solicitudes", f"/entregables?solicitud={s.id}",
                             "Entrega tu bitácora o resolutivo", detalle)
        if (s.estado == "contratada" and s.programa.clave in cumplimiento.CON_INFORME
                and cumplimiento.informe_de(sesion, s.id) is None
                and resultados.obtener(sesion, s.publicacion_id) is not None):
            yield _pendiente(f"informe:{s.id}", "mis_solicitudes", f"/informe-final?solicitud={s.id}",
                             "Entrega tu informe de actividades", detalle)


# ---- Delegación Regional ----
def _por_recibir(sesion: Session, usuario: Usuario):
    for s in _solicitudes(sesion, usuario, "enviada"):
        yield _pendiente(f"recibir:{s.id}", "recepcion", f"/recepcion/{s.id}",
                         "Revisa y recibe la solicitud", f"{s.prefolio} · {s.programa.nombre}")


def _poligonos_por_validar(sesion: Session, usuario: Usuario):
    for s in _solicitudes(sesion, usuario, "recibida"):
        poligono = poligonos.obtener(sesion, s.id)
        if poligonos.falta_validacion(poligono) and poligono.validacion != "devuelto":
            yield _pendiente(f"validar:{s.id}", "poligonos", f"/poligonos/{s.id}",
                             "Valida el polígono", _nombre(sesion, s))


def _firmas_por_validar(sesion: Session, usuario: Usuario):
    for contrato, s in _contratos(sesion, usuario, "firma_cargada"):
        yield _pendiente(f"validar-firma:{contrato.id}", "contratos", f"/contratos/{contrato.id}",
                         "Valida el contrato firmado", _nombre(sesion, s))


def _resoluciones(sesion: Session, usuario: Usuario):
    for fila in cumplimiento.pendientes(sesion, usuario):
        if fila["lista"] and cumplimiento.visita_de(sesion, fila["solicitud_id"]) is not None:
            yield _pendiente(f"resolucion:{fila['solicitud_id']}", "verificaciones",
                             f"/verificaciones/{fila['solicitud_id']}", "Emite la resolución de verificación",
                             f"{fila['folio']} · {fila['programa']}")


# ---- Técnico de campo y coordinación ----
def _mis_visitas(sesion: Session, usuario: Usuario):
    """Solo las visitas asignadas a esta persona: la Delegación puede diagnosticar, pero no las tiene asignadas."""
    for visita in visitas.listar(sesion, usuario):
        if visita.tecnico_id != usuario.id:
            continue
        s = obtener_solicitud(sesion, visita.solicitud_id)
        if visita.estado == "programada":
            yield _pendiente(f"visita:{visita.id}", "visitas", f"/visitas/{visita.id}",
                             "Realiza la visita que tienes asignada", _nombre(sesion, s))
        elif visita.estado == "realizada" and s.estado == "recibida":
            poligono = poligonos.obtener(sesion, s.id)
            if poligono is None:
                yield _pendiente(f"poligono:{s.id}", "poligonos", f"/poligonos/{s.id}",
                                 "Levanta el polígono del predio", _nombre(sesion, s))
            elif poligonos.validacion_activa() and poligono.validacion == "devuelto":
                yield _pendiente(f"devuelto:{s.id}", "poligonos", f"/poligonos/{s.id}",
                                 "Corrige el polígono que devolvió la Delegación", _nombre(sesion, s))


def _visitas_sin_tecnico(sesion: Session, usuario: Usuario):
    for s in visitas.sin_visita(sesion):
        yield _pendiente(f"sin-tecnico:{s.id}", "visitas", "/visitas",
                         "Visita sin técnico asignado", _nombre(sesion, s))


def _visitas_de_verificacion(sesion: Session, usuario: Usuario):
    for fila in cumplimiento.pendientes(sesion, usuario):
        if fila["lista"] and cumplimiento.visita_de(sesion, fila["solicitud_id"]) is None:
            yield _pendiente(f"verificar:{fila['solicitud_id']}", "visitas",
                             f"/verificaciones/{fila['solicitud_id']}", "Haz la visita de verificación",
                             f"{fila['folio']} · {fila['programa']}")


# ---- Dictamen, selección y comité ----
def _dictamenes_tecnicos(sesion: Session, usuario: Usuario):
    for s in dictamenes.elegibles_para_dictamen(sesion):
        dictamen = dictamenes.obtener(sesion, s.id)
        if (s.estado == "recibida" and not (dictamen and dictamen.estado == "emitido")
                and dictamenes.contexto(sesion, s)["expediente_completo"]):
            yield _pendiente(f"dictamen:{s.id}", "dictamenes", f"/dictamenes/{s.id}",
                             "Emite el dictamen técnico", _nombre(sesion, s))


def _dictamenes_juridicos(sesion: Session, usuario: Usuario):
    for s in _solicitudes(sesion, usuario, "dictaminada"):
        yield _pendiente(f"juridico:{s.id}", "juridico", f"/juridico/{s.id}",
                         "Emite el dictamen jurídico", _nombre(sesion, s))


def _priorizar(sesion: Session, usuario: Usuario):
    for c in priorizaciones.convocatorias(sesion):
        if c["factibles"] and c["propuesta"] in (None, "propuesta"):
            titulo = "Envía la propuesta al comité" if c["propuesta"] else "Genera la propuesta de priorización"
            yield _pendiente(f"priorizar:{c['id']}:{c['propuesta']}", "priorizacion", "/priorizacion",
                             titulo, f"{c['titulo']} · {c['factibles']} factible(s)")


def _sesiones_de_comite(sesion: Session, usuario: Usuario):
    for c in comites.convocatorias(sesion):
        if c["estado"] != "cerrada":
            yield _pendiente(f"comite:{c['id']}", "comite", f"/comite/{c['id']}",
                             "Registra la sesión del comité y emite el acta", c["titulo"])


def _resultados_por_publicar(sesion: Session, usuario: Usuario):
    for c in resultados.convocatorias_para_publicar(sesion):
        if not c["publicado"]:
            yield _pendiente(f"resultados:{c['id']}", "resultados", f"/resultados/{c['id']}",
                             "Publica los resultados", c["titulo"])


def _publicaciones_en_borrador(sesion: Session, usuario: Usuario):
    for p in sesion.scalars(select(Publicacion).where(Publicacion.publicada_en.is_(None)).order_by(Publicacion.id)):
        yield _pendiente(f"borrador-publicacion:{p.id}", "publicaciones", f"/admin/publicaciones/{p.id}",
                         "Termina y publica el borrador", p.titulo)


# ---- Contratos, apoyos y pagos ----
def _contratos_por_elaborar(sesion: Session, usuario: Usuario):
    con_contrato = select(Contrato.solicitud_id)
    for s in sesion.scalars(select(Solicitud).where(Solicitud.estado == "aprobada",
                                                    Solicitud.id.not_in(con_contrato)).order_by(Solicitud.id)):
        yield _pendiente(f"elaborar:{s.id}", "contratos", "/contratos", "Elabora el contrato", _nombre(sesion, s))
    for estado, titulo in (("borrador", "Envía el contrato a revisión jurídica"),
                           ("observado", "Corrige el contrato observado")):
        for contrato, s in _contratos(sesion, usuario, estado):
            yield _pendiente(f"{estado}:{contrato.id}", "contratos", f"/contratos/{contrato.id}",
                             titulo, _nombre(sesion, s))


def _contratos_por_revisar(sesion: Session, usuario: Usuario):
    for contrato, s in _contratos(sesion, usuario, "en_revision"):
        yield _pendiente(f"revisar:{contrato.id}", "contratos", f"/contratos/{contrato.id}",
                         "Libera u observa el contrato", _nombre(sesion, s))


def _apoyos_por_calcular(sesion: Session, usuario: Usuario):
    for fila in ministraciones.pendientes(sesion):
        yield _pendiente(f"apoyo:{fila['solicitud_id']}", "apoyos", f"/apoyos/{fila['solicitud_id']}",
                         "Calcula el apoyo", f"{fila['folio']} · {fila['programa']}")


def _pagos_por_solicitar(sesion: Session, usuario: Usuario):
    programadas = sesion.scalars(select(Ministracion).where(Ministracion.estado == "programada")
                                 .order_by(Ministracion.id))
    for m in programadas:
        s = obtener_solicitud(sesion, sesion.get(CalculoApoyo, m.calculo_id).solicitud_id)
        estados = ("verificada",) if m.condicion == "verificacion" else ("contratada", "verificada")
        if s.estado in estados:
            yield _pendiente(f"solicitar-pago:{m.id}", "pagos", f"/pagos/solicitar/{m.id}",
                             f"Solicita el pago de la ministración {m.numero}", _nombre(sesion, s))


def _pagos_por_registrar(sesion: Session, usuario: Usuario):
    for sp in sesion.scalars(select(SolicitudPago).where(SolicitudPago.estado.in_(("solicitada", "vencida")))
                             .order_by(SolicitudPago.solicitada_en, SolicitudPago.id)):
        if pagos.motivo_no_elegible(sesion, sp) is None:
            s = obtener_solicitud(sesion, sp.solicitud_id)
            yield _pendiente(f"pagar:{sp.id}", "pagos", f"/pagos/registrar/{sp.id}",
                             "Registra el pago", _nombre(sesion, s))


# ---- Seguimiento y cierre ----
def _incumplimientos(sesion: Session, usuario: Usuario):
    for s in _solicitudes(sesion, usuario, "posible_incumplimiento"):
        yield _pendiente(f"incumplimiento:{s.id}", "incidencias", f"/incumplimientos/{s.id}",
                         "Atiende el posible incumplimiento", _nombre(sesion, s))


def _sustituciones(sesion: Session, usuario: Usuario):
    for fila in sustituciones.bandeja(sesion)["pendientes"]:
        if fila["con_cabida"]:
            yield _pendiente(f"sustituir:{fila['solicitud_id']}", "sustituciones",
                             f"/sustituciones/{fila['solicitud_id']}", "Sustituye la baja con la lista de espera",
                             f"{fila['folio']} · {fila['programa']}")


def _cierres(sesion: Session, usuario: Usuario):
    for c in cierres.convocatorias(sesion):
        if not c["cerrada"] and not c["bloqueos"]:
            yield _pendiente(f"cierre:{c['id']}", "cierre", f"/cierre/{c['id']}",
                             "Ya puedes cerrar el ejercicio", c["titulo"])


# Permiso que habilita la acción -> regla. El orden sigue el proceso.
REGLAS = (
    ("publicaciones.gestionar", _publicaciones_en_borrador),
    ("solicitudes.gestionar_propias", _mis_solicitudes),
    ("solicitudes.recibir", _por_recibir),
    ("visitas.diagnosticar", _mis_visitas),
    ("visitas.programar", _visitas_sin_tecnico),
    ("poligonos.validar", _poligonos_por_validar),
    ("dictamenes.emitir", _dictamenes_tecnicos),
    ("juridico.dictaminar", _dictamenes_juridicos),
    ("priorizacion.gestionar", _priorizar),
    ("comite.aprobar", _sesiones_de_comite),
    ("resultados.publicar", _resultados_por_publicar),
    ("contratos.elaborar", _contratos_por_elaborar),
    ("contratos.revisar", _contratos_por_revisar),
    ("contratos.validar_firma", _firmas_por_validar),
    ("apoyos.calcular", _apoyos_por_calcular),
    ("pagos.solicitar", _pagos_por_solicitar),
    ("pagos.registrar", _pagos_por_registrar),
    ("cumplimiento.visitar", _visitas_de_verificacion),
    ("cumplimiento.verificar", _resoluciones),
    ("incidencias.registrar", _incumplimientos),
    ("sustituciones.aplicar", _sustituciones),
    ("cierre.ejecutar", _cierres),
)


def pendientes(sesion: Session, usuario: Usuario) -> list[dict]:
    permisos = autenticacion.permisos_de(usuario)
    return [p for permiso, regla in REGLAS if permiso in permisos for p in regla(sesion, usuario)]
