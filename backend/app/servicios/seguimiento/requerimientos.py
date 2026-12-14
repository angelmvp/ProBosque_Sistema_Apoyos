"""HU-08: documentación faltante con plazo en días hábiles y vencimiento."""
from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.excepciones import Conflicto, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.requisitos.modelos import DocumentoSolicitud, Requisito
from app.servicios.seguimiento import correo, expediente as exp
from app.servicios.seguimiento.modelos import Requerimiento
from app.servicios.seguimiento.plazos import dias_habiles_restantes, inhabiles, sumar_dias_habiles
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud

# Estado final al vencer el plazo, según el programa. Por confirmar con el área; por omisión «desechada».
ESTADO_AL_VENCER = {}


def abrir(sesion: Session, solicitud: Solicitud, usuario: Usuario, mensaje: str = "") -> Requerimiento:
    """La Delegación registró faltantes: guarda la lista, calcula la fecha límite y avisa por correo."""
    if solicitud.estado != "con_faltantes":
        raise Conflicto("La solicitud no tiene documentos faltantes.")
    for previo in sesion.scalars(select(Requerimiento).where(
            Requerimiento.solicitud_id == solicitud.id, Requerimiento.estado == "abierto")):
        previo.estado = "cumplido"  # un requerimiento nuevo sustituye al anterior
        previo.cerrado_en = datetime.now(ZONA)
    pendientes = solicitudes.pendientes_de_cumplir(sesion, solicitud)
    lista = [{"clave": item["clave"], "nombre": item["nombre"],
              "motivo": item["observacion"] if item["resultado"] == "no_cumple" and item["observacion"]
              else "No presentado" if not item["archivo_id"] else "Pendiente de revisión"}
             for item in pendientes]
    dias = obtener_configuracion().plazo_subsanacion_dias_habiles
    hoy = fecha_hoy()
    limite = sumar_dias_habiles(hoy, dias, inhabiles(sesion))
    requerimiento = Requerimiento(solicitud_id=solicitud.id, faltantes=lista, mensaje=mensaje.strip(),
                                  plazo_dias_habiles=dias, fecha_limite=limite, creado_por_id=usuario.id)
    sesion.add(requerimiento)
    sesion.flush()
    renglones = "\n".join(f"- {item['nombre']}: {item['motivo']}" for item in lista)
    correo.enviar(
        sesion, destinatario=solicitud.solicitante.correo, tipo="faltantes", solicitud_id=solicitud.id,
        asunto=f"PROBOSQUE: documentación faltante en tu solicitud {solicitud.prefolio}",
        cuerpo=(f"Hola {solicitud.solicitante.nombre},\n\nLa Delegación revisó tu solicitud "
                f"{solicitud.prefolio} y faltan o no cumplen estos documentos:\n{renglones}\n\n"
                f"Tienes {dias} días hábiles para completarlos: la fecha límite es el "
                f"{limite.strftime('%d/%m/%Y')}. Entra al sistema, repón los documentos y reenvía la "
                f"solicitud. Si no se completa en el plazo, la solicitud se desechará.\n"
                + (f"\nObservación de la Delegación: {mensaje.strip()}\n" if mensaje.strip() else "")))
    registrar(sesion, accion="requerimiento_abierto", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", detalle=f"limite={limite.isoformat()}", usuario_id=usuario.id)
    return requerimiento


def minuta_de_faltantes(sesion: Session, solicitud: Solicitud, expediente, usuario: Usuario) -> None:
    """Si hubo documentos faltantes antes del folio, el expediente guarda qué faltó, para cuándo y cuándo se cerró."""
    previos = list(sesion.scalars(select(Requerimiento).where(
        Requerimiento.solicitud_id == solicitud.id).order_by(Requerimiento.id)))
    if not previos:
        return
    detalle = []
    for numero, previo in enumerate(previos, start=1):
        cierre = previo.cerrado_en.astimezone(ZONA) if previo.cerrado_en else datetime.now(ZONA)
        detalle += [f"Requerimiento {numero} del {previo.creado_en.astimezone(ZONA).strftime('%d/%m/%Y')}: "
                    f"fecha límite {previo.fecha_limite.strftime('%d/%m/%Y')}, atendido el "
                    f"{cierre.strftime('%d/%m/%Y')}.",
                    *[f"  Faltó: {item['nombre']} ({item['motivo']})" for item in previo.faltantes]]
    exp.minuta_de_paso(sesion, expediente, "Documentos faltantes y su entrega", "faltantes", detalle,
                       _nombre(usuario),
                       documentos=sorted({item["nombre"] for previo in previos for item in previo.faltantes}))


def _nombre(usuario: Usuario) -> str:
    return " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))


def abierto_de(sesion: Session, solicitud_id: int) -> Requerimiento | None:
    return sesion.scalar(select(Requerimiento).where(
        Requerimiento.solicitud_id == solicitud_id, Requerimiento.estado == "abierto"))


def ultimo_de(sesion: Session, solicitud_id: int) -> Requerimiento | None:
    return sesion.scalar(select(Requerimiento).where(Requerimiento.solicitud_id == solicitud_id)
                         .order_by(Requerimiento.id.desc()))


def etiqueta(requerimiento: Requerimiento, no_habiles: set[date], hoy: date | None = None) -> dict:
    hoy = hoy or fecha_hoy()
    restantes = dias_habiles_restantes(hoy, requerimiento.fecha_limite, no_habiles)
    if requerimiento.estado == "vencido" or (requerimiento.estado == "abierto" and hoy > requerimiento.fecha_limite):
        situacion = "vencido"
    elif requerimiento.estado == "cumplido":
        situacion = "cumplido"
    elif restantes <= obtener_configuracion().dias_aviso_por_vencer:
        situacion = "por_vencer"
    else:
        situacion = "en_plazo"
    return {"id": requerimiento.id, "estado": requerimiento.estado, "situacion": situacion,
            "dias_restantes": max(restantes, 0), "fecha_limite": requerimiento.fecha_limite,
            "plazo_dias_habiles": requerimiento.plazo_dias_habiles, "faltantes": requerimiento.faltantes,
            "mensaje": requerimiento.mensaje, "creado_en": requerimiento.creado_en}


def vencer(sesion: Session, solicitud_id: int | None = None, hoy: date | None = None) -> list[Solicitud]:
    """Marca como vencidos los requerimientos cuya fecha límite ya pasó y desecha la solicitud."""
    hoy = hoy or fecha_hoy()
    consulta = select(Requerimiento).where(Requerimiento.estado == "abierto",
                                           Requerimiento.fecha_limite < hoy)
    if solicitud_id is not None:
        consulta = consulta.where(Requerimiento.solicitud_id == solicitud_id)
    afectadas = []
    for requerimiento in sesion.scalars(consulta):
        solicitud = sesion.get(Solicitud, requerimiento.solicitud_id)
        requerimiento.estado = "vencido"
        requerimiento.cerrado_en = datetime.now(ZONA)
        if solicitud.estado == "con_faltantes":
            solicitud.estado = ESTADO_AL_VENCER.get(solicitud.programa.clave, "desechada")
            correo.enviar(
                sesion, destinatario=solicitud.solicitante.correo, tipo="vencimiento",
                solicitud_id=solicitud.id,
                asunto=f"PROBOSQUE: tu solicitud {solicitud.prefolio} fue desechada",
                cuerpo=(f"Venció el plazo ({requerimiento.fecha_limite.strftime('%d/%m/%Y')}) para "
                        f"completar la documentación de tu solicitud {solicitud.prefolio} y se marcó "
                        f"como {solicitud.estado.replace('_', ' ')}."))
            registrar(sesion, accion="requerimiento_vencido", recurso=f"solicitud:{solicitud.id}",
                      resultado="exitoso", detalle=solicitud.estado)
            afectadas.append(solicitud)
    sesion.flush()
    return afectadas


def reenviar(sesion: Session, solicitud: Solicitud, usuario: Usuario) -> Solicitud:
    """La persona repuso los documentos: la solicitud vuelve a revisión en la Delegación."""
    vencer(sesion, solicitud.id)
    if solicitud.estado != "con_faltantes":
        raise Conflicto("La solicitud ya no admite cambios: "
                        + ("el plazo venció." if solicitud.estado in {"desechada", "no_procedente"}
                           else "no tiene faltantes abiertos."))
    requerimiento = abierto_de(sesion, solicitud.id)
    if requerimiento is None:
        raise NoEncontrado("No hay un requerimiento abierto.")
    pendientes = []
    for item in requerimiento.faltantes:
        requisito = sesion.scalar(select(Requisito).where(Requisito.clave == item["clave"]))
        documento = sesion.get(DocumentoSolicitud, (solicitud.id, requisito.id))
        if documento is None or not documento.archivo_id or documento.resultado == "no_cumple":
            pendientes.append(item["nombre"])
    if pendientes:
        from app.nucleo.excepciones import DatosInvalidos
        raise DatosInvalidos("Aún faltan documentos por reponer.",
                             [{"campo": "documentos", "mensaje": f"Falta reponer: {nombre}."}
                              for nombre in pendientes])
    requerimiento.estado = "cumplido"
    requerimiento.cerrado_en = datetime.now(ZONA)
    solicitud.estado = "enviada"
    registrar(sesion, accion="requerimiento_atendido", recurso=f"solicitud:{solicitud.id}",
              resultado="exitoso", usuario_id=usuario.id)
    return solicitud
