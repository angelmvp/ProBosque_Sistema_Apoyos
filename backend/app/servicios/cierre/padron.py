"""Padrón de personas beneficiarias (2026-12-13): quienes ya recibieron el apoyo, no solo las aprobadas.

Una solicitud es «beneficiaria» cuando tiene al menos un pago registrado. El nombre sale censurado salvo que
`RESULTADOS_NOMBRE_COMPLETO` esté activo (privacidad, igual que en los resultados publicados)."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.tiempo import ZONA
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.cierre.modelos import CierreConvocatoria
from app.servicios.pagos.modelos import Pago, SolicitudPago
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.resultados.servicio import censurar_nombre
from app.servicios.solicitudes.modelos import RegistroRefrendo, Solicitud
from app.servicios.solicitudes.pdf import construir_pdf
from app.servicios.solicitudes.resumen import dinero, folio_de, nombre_de


def monto_recibido(sesion: Session, solicitud_id: int) -> Decimal:
    return Decimal(sesion.scalar(select(func.coalesce(func.sum(Pago.monto), 0)).join(
        SolicitudPago, SolicitudPago.id == Pago.solicitud_pago_id).where(
        SolicitudPago.solicitud_id == solicitud_id)))


def es_beneficiaria(sesion: Session, solicitud_id: int) -> bool:
    """Marca de beneficiaria: ya recibió (al menos) un pago."""
    return monto_recibido(sesion, solicitud_id) > 0


def _curp(solicitud: Solicitud) -> str:
    return str((solicitud.datos_502 or {}).get("curp", "")).strip().upper()


def registrar_refrendo(sesion: Session, solicitud: Solicitud, publicacion: Publicacion) -> None:
    """Al concluir un apoyo, su folio queda como registro previo: la persona podrá citarlo como refrendo."""
    folio = folio_de(sesion, solicitud.id)
    curp = _curp(solicitud)
    anio = publicacion.vigencia_inicio.year
    if not folio or not curp or sesion.scalar(select(RegistroRefrendo.id).where(
            RegistroRefrendo.anio == anio, RegistroRefrendo.folio == folio)):
        return
    datos = solicitud.datos_501 or {}
    try:
        superficie = Decimal(str(datos.get("superficie_total", "")).replace(",", ".").strip())
    except ArithmeticError:
        superficie = None
    sesion.add(RegistroRefrendo(
        anio=anio, folio=folio, curp=curp, nombre=nombre_de(solicitud)[:200], programa_clave=solicitud.programa.clave,
        predio=str(datos.get("predio_nombre", ""))[:200], superficie_ha=superficie,
        municipio=solicitud.municipio.nombre))


def refrendo_declarado(solicitud: Solicitud) -> bool:
    """La persona dijo en la solicitud (FO-PB-501) que es refrendo y capturó al menos un folio."""
    refrendo = (solicitud.datos_501 or {}).get("refrendo")
    return (isinstance(refrendo, dict) and refrendo.get("aplica") == "si"
            and any(isinstance(f, dict) and str(f.get("folio", "")).strip() for f in refrendo.get("folios") or []))


def apoyo_previo(sesion: Session, solicitud: Solicitud) -> str:
    """Motivo por el que la persona ya fue beneficiaria, o "" si es primera vez.

    Primero lo que declaró (refrendo); si lo olvidó, el sistema lo busca por CURP en los registros previos y
    en los pagos de otras solicitudes."""
    if refrendo_declarado(solicitud):
        return "Declaró refrendo en su solicitud"
    curp = _curp(solicitud)
    if not curp:
        return ""
    if sesion.scalar(select(RegistroRefrendo.id).where(func.upper(RegistroRefrendo.curp) == curp).limit(1)):
        return "Su CURP aparece en los registros de apoyos previos"
    for otra in sesion.scalars(select(Solicitud).where(Solicitud.id != solicitud.id,
                                                       Solicitud.solicitante_id == solicitud.solicitante_id)):
        if _curp(otra) == curp and es_beneficiaria(sesion, otra.id):
            return "Recibió pagos de una solicitud anterior"
    return ""


def beneficiarias(sesion: Session, publicacion_id: int) -> list[dict]:
    completo = obtener_configuracion().resultados_nombre_completo
    filas = []
    for solicitud in sesion.scalars(select(Solicitud).where(Solicitud.publicacion_id == publicacion_id)
                                    .order_by(Solicitud.id)):
        monto = monto_recibido(sesion, solicitud.id)
        if monto > 0:
            nombre = nombre_de(solicitud)
            filas.append({"folio": folio_de(sesion, solicitud.id) or solicitud.prefolio,
                          "nombre": nombre if completo else censurar_nombre(nombre),
                          "municipio": solicitud.municipio.nombre, "monto": dinero(monto),
                          "estado": solicitud.estado})
    return filas


def construir(sesion: Session, publicacion: Publicacion, usuario: Usuario) -> bytes:
    filas = beneficiarias(sesion, publicacion.id)
    lineas = ["PROBOSQUE - PADRÓN DE PERSONAS BENEFICIARIAS (documento de demostración)",
              f"Convocatoria: {publicacion.titulo} ({publicacion.programa.nombre})",
              f"Generado: {datetime.now(ZONA).strftime('%d/%m/%Y %H:%M')}",
              f"Personas beneficiarias: {len(filas)}"]
    lineas += [f"{n}. {f['folio']} - {f['nombre']} - {f['municipio']} - ${f['monto']}"
               for n, f in enumerate(filas, start=1)]
    firmante = " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))
    return construir_pdf(lineas, [(firmante, "Emite el padrón")])


# HU-30 (mockup HU30): padrón vivo, a lo largo de los ejercicios. Una fila por apoyo con al menos un pago.
def _estatus(solicitud: Solicitud) -> str:
    return "concluido" if solicitud.estado == "concluida" else "activo"


def listado(sesion: Session, texto: str = "", programa: str = "") -> list[dict]:
    """Personas que ya cerraron su ejercicio (solicitud concluida) y recibieron el apoyo, de todos los ejercicios.
    `texto` busca en nombre o folio."""
    completo = obtener_configuracion().resultados_nombre_completo
    texto = texto.strip().lower()
    consulta = select(Solicitud).join(Publicacion, Publicacion.id == Solicitud.publicacion_id).where(
        Solicitud.estado == "concluida").order_by(Solicitud.id)
    if programa:
        consulta = consulta.where(Publicacion.programa.has(clave=programa))
    filas = []
    for solicitud in sesion.scalars(consulta):
        monto = monto_recibido(sesion, solicitud.id)
        if monto <= 0:
            continue
        publicacion = sesion.get(Publicacion, solicitud.publicacion_id)
        nombre, folio = nombre_de(solicitud), folio_de(sesion, solicitud.id) or solicitud.prefolio
        if texto and texto not in nombre.lower() and texto not in (folio or "").lower():
            continue
        filas.append({"solicitud_id": solicitud.id, "folio": folio, "nombre": nombre if completo else censurar_nombre(nombre),
                      "programa": solicitud.programa.nombre, "ejercicio": publicacion.vigencia_inicio.year,
                      "estatus": _estatus(solicitud), "monto": dinero(monto)})
    return filas


def historial(sesion: Session, solicitud_id: int) -> dict | None:
    """Apoyo, pagos y cierre de una persona beneficiaria; None si la solicitud no es beneficiaria."""
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None or not es_beneficiaria(sesion, solicitud_id):
        return None
    publicacion = sesion.get(Publicacion, solicitud.publicacion_id)
    pagos = sesion.scalars(select(Pago).join(SolicitudPago, SolicitudPago.id == Pago.solicitud_pago_id).where(
        SolicitudPago.solicitud_id == solicitud_id).order_by(Pago.fecha, Pago.id))
    cierre = sesion.scalar(select(CierreConvocatoria).where(CierreConvocatoria.publicacion_id == publicacion.id))
    return {"folio": folio_de(sesion, solicitud_id) or solicitud.prefolio, "programa": solicitud.programa.nombre,
            "ejercicio": publicacion.vigencia_inicio.year, "estatus": _estatus(solicitud),
            "pagos": [{"fecha": p.fecha, "monto": dinero(p.monto), "medio": p.medio} for p in pagos],
            "cierre": cierre.cerrado_en if cierre and solicitud.estado == "concluida" else None}
