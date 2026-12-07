"""HU-09: programar visitas de campo y registrar el diagnóstico del predio."""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import AccesoDenegado, Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios.archivos.almacenamiento import guardar_archivo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.modelos import Visita
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.pdf import construir_pdf

COBERTURAS = ("Densa", "Media", "Baja", "Degradada", "Sin cobertura")
ACCESIBILIDAD = ("Buena", "Regular", "Difícil", "Sin acceso vehicular")
ROL_TECNICO = "tecnico_campo"
EVIDENCIAS_EXT = {".jpg", ".jpeg", ".png", ".pdf"}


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
    consulta = select(Visita).order_by(Visita.fecha_programada, Visita.id)
    visitas = list(sesion.scalars(consulta))
    resultado = []
    for visita in visitas:
        try:
            exigir_acceso(sesion, visita, usuario)
            resultado.append(visita)
        except AccesoDenegado:
            continue
    return resultado


def tecnicos(sesion: Session) -> list[Usuario]:
    return [u for u in sesion.scalars(select(Usuario).where(Usuario.activo.is_(True)))
            if u.rol.clave == ROL_TECNICO]


def programables(sesion: Session) -> list[Solicitud]:
    """Solicitudes con folio sin visita vigente (programada) ni realizada."""
    resultado = []
    for solicitud in sesion.scalars(select(Solicitud).where(Solicitud.estado == "recibida")
                                    .order_by(Solicitud.id)):
        ultima = ultima_de(sesion, solicitud.id)
        if ultima is None or ultima.estado == "no_realizada":
            resultado.append(solicitud)
    return resultado


def ultima_de(sesion: Session, solicitud_id: int) -> Visita | None:
    return sesion.scalar(select(Visita).where(Visita.solicitud_id == solicitud_id)
                         .order_by(Visita.id.desc()))


def programar(sesion: Session, solicitud: Solicitud, fecha: date, tecnico_id: int,
              usuario: Usuario) -> Visita:
    if solicitud.estado != "recibida":
        raise Conflicto("Solo se programan visitas de solicitudes con folio (recibidas).")
    if fecha < fecha_hoy():
        raise DatosInvalidos("La fecha de la visita no puede ser anterior a hoy.",
                             [{"campo": "fecha", "mensaje": "Elige hoy o una fecha futura."}])
    tecnico = sesion.get(Usuario, tecnico_id)
    if tecnico is None or tecnico.rol.clave != ROL_TECNICO or not tecnico.activo:
        raise DatosInvalidos("El técnico asignado no es válido.",
                             [{"campo": "tecnico_id", "mensaje": "Elige una persona técnica de campo."}])
    ultima = ultima_de(sesion, solicitud.id)
    if ultima is not None and ultima.estado != "no_realizada":
        raise Conflicto("La solicitud ya tiene una visita programada o realizada.")
    visita = Visita(solicitud_id=solicitud.id, fecha_programada=fecha, tecnico_id=tecnico.id,
                    programada_por_id=usuario.id)
    sesion.add(visita)
    exp.de_solicitud(sesion, solicitud).estado = "en_visita"
    sesion.flush()
    correo.enviar(
        sesion, destinatario=solicitud.solicitante.correo, tipo="visita", solicitud_id=solicitud.id,
        asunto=f"PROBOSQUE: visita técnica a tu predio ({solicitud.prefolio})",
        cuerpo=(f"Se programó una visita técnica a tu predio el {fecha.strftime('%d/%m/%Y')}. "
                f"La realizará {_nombre(tecnico)}. Por favor, facilita el acceso al predio."))
    registrar(sesion, accion="visita_programada", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=fecha.isoformat(), usuario_id=usuario.id)
    return visita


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
    if not nombre.lower().endswith(tuple(EVIDENCIAS_EXT)):
        raise DatosInvalidos("La evidencia debe ser una fotografía (JPG o PNG) o un PDF.")
    archivo = guardar_archivo(sesion, nombre, contenido)
    visita.evidencias = [*visita.evidencias, archivo.id]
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
    ])
    archivo = guardar_archivo(sesion, f"diagnostico-{expediente.folio}.pdf", contenido)
    exp.agregar_documento(sesion, expediente, archivo.id, "diagnostico_visita", "Diagnóstico del predio")
    for evidencia in visita.evidencias:
        exp.agregar_documento(sesion, expediente, evidencia, "evidencia_visita", "Evidencia de la visita")
    registrar(sesion, accion="visita_realizada", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", usuario_id=usuario.id)
    return visita


def no_realizada(sesion: Session, visita: Visita, usuario: Usuario, causa: str) -> Visita:
    """La visita no se hizo: se registra la causa, el expediente queda en espera y se puede reprogramar."""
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
    return visita
