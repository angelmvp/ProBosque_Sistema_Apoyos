"""HU-09: cola de visitas de campo (FIFO, asignación automática) y diagnóstico del predio.

Corrección del profesor: la visita no se programa a mano. En cuanto la Delegación genera el folio,
la solicitud entra a la cola en orden de folio y se asigna sola a la persona técnica de campo con
menos visitas pendientes (en empate, a la que lleva menos en total: así se turnan).
"""
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import AccesoDenegado, Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios.archivos.almacenamiento import guardar_archivo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.archivos.modelos import Archivo
from app.servicios.bitacora.servicio import registrar
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.modelos import Visita
from app.servicios.solicitudes.modelos import Folio, Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

COBERTURAS = ("Densa", "Media", "Baja", "Degradada", "Sin cobertura")
ACCESIBILIDAD = ("Buena", "Regular", "Difícil", "Sin acceso vehicular")
ROL_TECNICO = "tecnico_campo"
EVIDENCIAS_EXT = {".jpg", ".jpeg", ".png", ".pdf"}
MAX_EVIDENCIAS = 3  # pedido del equipo (2026-12-09): a lo más 3 evidencias por visita


def _nombre(usuario: Usuario) -> str:
    return " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))


def visita_o_404(sesion: Session, visita_id: int) -> Visita:
    visita = sesion.get(Visita, visita_id)
    if visita is None:
        raise NoEncontrado("La visita no existe.")
    return visita


def exigir_acceso(sesion: Session, visita: Visita, usuario: Usuario) -> Solicitud:
    """Delegación: solo su región. Técnico de campo: solo sus visitas. Coordinación y dirección: todas."""
    solicitud = sesion.get(Solicitud, visita.solicitud_id)
    if usuario.rol.clave == ROL_TECNICO and visita.tecnico_id != usuario.id:
        raise AccesoDenegado("La visita está asignada a otra persona técnica.")
    if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
        raise AccesoDenegado("La visita no pertenece a tu delegación.")
    return solicitud


def listar(sesion: Session, usuario: Usuario) -> list[Visita]:
    """Visitas en orden de la cola: por folio (orden de recepción) y, dentro de cada folio, por visita."""
    consulta = (select(Visita).join(Folio, Folio.solicitud_id == Visita.solicitud_id)
                .order_by(Folio.id, Visita.id))
    resultado = []
    for visita in sesion.scalars(consulta):
        try:
            exigir_acceso(sesion, visita, usuario)
            resultado.append(visita)
        except AccesoDenegado:
            continue
    return resultado


def posiciones_en_cola(sesion: Session) -> dict[int, int]:
    """Lugar en la cola (1, 2, 3…) de cada visita pendiente, en orden de folio."""
    pendientes = sesion.scalars(select(Visita.id).join(Folio, Folio.solicitud_id == Visita.solicitud_id)
                                .where(Visita.estado == "programada").order_by(Folio.id, Visita.id))
    return {visita_id: lugar for lugar, visita_id in enumerate(pendientes, start=1)}


def tecnicos(sesion: Session) -> list[Usuario]:
    return [u for u in sesion.scalars(select(Usuario).where(Usuario.activo.is_(True)).order_by(Usuario.id))
            if u.rol.clave == ROL_TECNICO]


def _carga(sesion: Session, tecnico: Usuario) -> tuple[int, int, int]:
    pendientes = sesion.scalar(select(func.count()).select_from(Visita).where(
        Visita.tecnico_id == tecnico.id, Visita.estado == "programada"))
    total = sesion.scalar(select(func.count()).select_from(Visita).where(Visita.tecnico_id == tecnico.id))
    return pendientes, total, tecnico.id


def elegir_tecnico(sesion: Session) -> Usuario | None:
    """Sin regiones: cualquier persona técnica atiende cualquier predio. Gana la menos cargada."""
    disponibles = tecnicos(sesion)
    return min(disponibles, key=lambda t: _carga(sesion, t)) if disponibles else None


def sin_visita(sesion: Session) -> list[Solicitud]:
    """Solicitudes con folio que esperan entrar a la cola (sin visita, o con la última no realizada)."""
    resultado = []
    for solicitud in sesion.scalars(select(Solicitud).join(Folio, Folio.solicitud_id == Solicitud.id)
                                    .where(Solicitud.estado == "recibida").order_by(Folio.id)):
        ultima = ultima_de(sesion, solicitud.id)
        if ultima is None or ultima.estado == "no_realizada":
            resultado.append(solicitud)
    return resultado


def ultima_de(sesion: Session, solicitud_id: int) -> Visita | None:
    return sesion.scalar(select(Visita).where(Visita.solicitud_id == solicitud_id)
                         .order_by(Visita.id.desc()))


def asignar(sesion: Session, solicitud: Solicitud, usuario: Usuario) -> Visita | None:
    """Mete la solicitud a la cola con la persona técnica menos cargada y avisa a la persona solicitante.

    No hace nada si la solicitud no tiene folio, si ya tiene visita pendiente o realizada, o si no hay
    personas técnicas activas (en ese caso se asigna después, al consultar la cola)."""
    if solicitud.estado != "recibida":
        return None
    ultima = ultima_de(sesion, solicitud.id)
    if ultima is not None and ultima.estado != "no_realizada":
        return None
    tecnico = elegir_tecnico(sesion)
    if tecnico is None:
        return None
    visita = Visita(solicitud_id=solicitud.id, fecha_programada=fecha_hoy(), tecnico_id=tecnico.id,
                    programada_por_id=usuario.id)
    sesion.add(visita)
    expediente = exp.de_solicitud(sesion, solicitud)
    expediente.estado = "en_visita"
    sesion.flush()
    correo.enviar(
        sesion, destinatario=solicitud.solicitante.correo, tipo="visita", solicitud_id=solicitud.id,
        asunto=f"PROBOSQUE: visita técnica a tu predio ({expediente.folio})",
        cuerpo=(f"Tu solicitud con folio {expediente.folio} entró a la cola de visitas técnicas. "
                f"La atenderá {_nombre(tecnico)}, quien te contactará para acordar el acceso al predio."))
    registrar(sesion, accion="visita_asignada", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=_nombre(tecnico), usuario_id=usuario.id)
    return visita


def asignar_pendientes(sesion: Session, usuario: Usuario) -> list[Visita]:
    """Asigna, en orden de folio, las solicitudes que se quedaron fuera de la cola (por ejemplo, las
    recibidas cuando no había personas técnicas activas o antes de este cambio)."""
    return [v for v in (asignar(sesion, s, usuario) for s in sin_visita(sesion)) if v is not None]


def reasignar(sesion: Session, visita: Visita, usuario: Usuario) -> bool:
    """Supuesto del equipo (para destrabar, p. ej. un técnico enfermo): la Coordinación técnica pulsa
    «Reasignar» y la visita pendiente pasa a la otra persona técnica menos cargada, sin perder su lugar
    en la cola. Si no hay otra disponible, la visita sigue en cola igual. Devuelve si se reasignó."""
    _exigir_programada(visita)
    otros = [t for t in tecnicos(sesion) if t.id != visita.tecnico_id]
    if not otros:
        return False
    tecnico = min(otros, key=lambda t: _carga(sesion, t))
    anterior = sesion.get(Usuario, visita.tecnico_id)
    visita.tecnico_id = tecnico.id
    solicitud = sesion.get(Solicitud, visita.solicitud_id)
    folio = exp.de_solicitud(sesion, solicitud).folio
    correo.enviar(
        sesion, destinatario=solicitud.solicitante.correo, tipo="visita", solicitud_id=solicitud.id,
        asunto=f"PROBOSQUE: cambio de técnico para la visita a tu predio ({folio})",
        cuerpo=(f"La visita técnica de tu solicitud con folio {folio} ahora la atenderá {_nombre(tecnico)}, "
                "quien te contactará para acordar el acceso al predio. Tu lugar en la cola no cambia."))
    registrar(sesion, accion="visita_reasignada", recurso=f"visita:{visita.id}", resultado="exitoso",
              detalle=f"{_nombre(anterior)} -> {_nombre(tecnico)}", usuario_id=usuario.id)
    return True


def _exigir_programada(visita: Visita) -> None:
    if visita.estado != "programada":
        raise Conflicto("La visita ya fue cerrada.")


def guardar_diagnostico(sesion: Session, visita: Visita, usuario: Usuario, datos: dict) -> Visita:
    _exigir_programada(visita)
    cobertura = (datos.get("cobertura") or "").strip()
    accesibilidad = (datos.get("accesibilidad") or "").strip()
    errores = []
    if cobertura and cobertura not in COBERTURAS:
        errores.append({"campo": "cobertura", "mensaje": "Opción no válida."})
    if accesibilidad and accesibilidad not in ACCESIBILIDAD:
        errores.append({"campo": "accesibilidad", "mensaje": "Opción no válida."})
    if errores:
        raise DatosInvalidos("Revisa el diagnóstico.", errores)
    visita.diagnostico = {"cobertura": cobertura, "accesibilidad": accesibilidad,
                          "observaciones": (datos.get("observaciones") or "").strip()}
    registrar(sesion, accion="diagnostico_guardado", recurso=f"visita:{visita.id}",
              resultado="exitoso", usuario_id=usuario.id)
    return visita


def agregar_evidencia(sesion: Session, visita: Visita, usuario: Usuario, nombre: str,
                      contenido: bytes) -> Visita:
    _exigir_programada(visita)
    if len(visita.evidencias) >= MAX_EVIDENCIAS:
        raise DatosInvalidos(f"Solo se permiten {MAX_EVIDENCIAS} evidencias por visita. Borra una para adjuntar otra.")
    if not nombre.lower().endswith(tuple(EVIDENCIAS_EXT)):
        raise DatosInvalidos("La evidencia debe ser una fotografía (JPG o PNG) o un PDF.")
    archivo = guardar_archivo(sesion, nombre, contenido)
    visita.evidencias = [*visita.evidencias, archivo.id]
    return visita


def quitar_evidencia(sesion: Session, visita: Visita, usuario: Usuario, archivo_id: int) -> Visita:
    """Borra una evidencia mientras la visita sigue abierta. El archivo se conserva en el almacenamiento."""
    _exigir_programada(visita)
    if archivo_id not in visita.evidencias:
        raise NoEncontrado("La evidencia no existe.")
    visita.evidencias = [a for a in visita.evidencias if a != archivo_id]
    registrar(sesion, accion="evidencia_borrada", recurso=f"visita:{visita.id}", resultado="exitoso",
              detalle=f"archivo:{archivo_id}", usuario_id=usuario.id)
    return visita


def cerrar(sesion: Session, visita: Visita, usuario: Usuario) -> Visita:
    """Cierra la visita: el diagnóstico queda en el expediente con fecha y responsable."""
    _exigir_programada(visita)
    solicitud = sesion.get(Solicitud, visita.solicitud_id)
    faltan = []
    if not visita.diagnostico.get("cobertura"):
        faltan.append({"campo": "cobertura", "mensaje": "Indica la condición de la cobertura forestal."})
    if not visita.diagnostico.get("accesibilidad"):
        faltan.append({"campo": "accesibilidad", "mensaje": "Indica la accesibilidad al predio."})
    if not visita.evidencias:
        faltan.append({"campo": "evidencias", "mensaje": "Adjunta al menos una evidencia fotográfica."})
    if faltan:
        raise DatosInvalidos("No se puede cerrar la visita: el diagnóstico está incompleto.", faltan)
    visita.estado = "realizada"
    visita.cerrada_en = datetime.now(ZONA)
    visita.cerrada_por_id = usuario.id
    expediente = exp.de_solicitud(sesion, solicitud)
    # Si el polígono ya se capturó (se permite antes de cerrar la visita), el expediente no retrocede.
    if expediente.estado not in ("poligono_registrado", "poligono_validado", "poligono_devuelto", "no_elegible"):
        expediente.estado = "diagnosticado"
    tecnico = sesion.get(Usuario, visita.tecnico_id)
    contenido = construir_pdf([
        "PROBOSQUE - DIAGNÓSTICO DEL PREDIO",
        f"Folio: {expediente.folio}    Prefolio: {solicitud.prefolio}",
        f"Visita programada: {visita.fecha_programada.strftime('%d/%m/%Y')}    "
        f"Cierre: {visita.cerrada_en.astimezone(ZONA).strftime('%d/%m/%Y %H:%M')}",
        f"Responsable de la visita: {_nombre(tecnico)}    Cierra: {_nombre(usuario)}",
        f"Condición de la cobertura forestal: {visita.diagnostico['cobertura']}",
        f"Accesibilidad al predio: {visita.diagnostico['accesibilidad']}",
        f"Observaciones: {visita.diagnostico.get('observaciones') or 'Sin observaciones'}",
        f"Evidencias adjuntas: {len(visita.evidencias)}",
    ], [(_nombre(tecnico), "Técnico de campo · Realizó la visita"),
        *([(_nombre(usuario), "Cerró la visita")] if usuario.id != tecnico.id else [])])
    archivo = guardar_archivo(sesion, f"diagnostico-{expediente.folio}.pdf", contenido)
    exp.agregar_documento(sesion, expediente, archivo.id, "diagnostico_visita", "Diagnóstico del predio")
    for evidencia in visita.evidencias:
        exp.agregar_documento(sesion, expediente, evidencia, "evidencia_visita", "Evidencia de la visita")
    anexos = [sesion.get(Archivo, evidencia).nombre_original for evidencia in visita.evidencias]
    exp.minuta_de_paso(sesion, expediente, "Visita técnica", "visita", [
        f"Técnico de campo que visitó: {_nombre(tecnico)}.",
        f"Visita programada: {visita.fecha_programada.strftime('%d/%m/%Y')}. "
        f"Cerrada: {visita.cerrada_en.astimezone(ZONA).strftime('%d/%m/%Y %H:%M')}.",
        f"Cobertura forestal: {visita.diagnostico['cobertura']}.",
        f"Accesibilidad: {visita.diagnostico['accesibilidad']}.",
        f"Observaciones: {visita.diagnostico.get('observaciones') or 'Sin observaciones'}",
        f"Evidencias adjuntas: {len(anexos)}."], _nombre(usuario),
        documentos=["Diagnóstico del predio", *[f"Evidencia: {nombre}" for nombre in anexos]])
    registrar(sesion, accion="visita_realizada", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", usuario_id=usuario.id)
    return visita


def no_realizada(sesion: Session, visita: Visita, usuario: Usuario, causa: str) -> Visita:
    """La visita no se hizo: se registra la causa y la solicitud regresa sola a la cola, en su lugar
    por folio, con la persona técnica menos cargada."""
    _exigir_programada(visita)
    causa = causa.strip()
    if not causa:
        raise DatosInvalidos("Registra la causa por la que no se realizó la visita.",
                             [{"campo": "causa", "mensaje": "La causa es obligatoria."}])
    solicitud = sesion.get(Solicitud, visita.solicitud_id)
    visita.estado = "no_realizada"
    visita.causa_no_realizada = causa
    visita.cerrada_en = datetime.now(ZONA)
    visita.cerrada_por_id = usuario.id
    exp.de_solicitud(sesion, solicitud).estado = "en_espera"
    registrar(sesion, accion="visita_no_realizada", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=causa, usuario_id=usuario.id)
    sesion.flush()
    asignar(sesion, solicitud, usuario)
    return visita
