"""Ayudas para ligar productos del seguimiento (diagnóstico, dictamen) al expediente."""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.tiempo import ZONA
from app.servicios.archivos.almacenamiento import guardar_pdf
from app.servicios.solicitudes.pdf import construir_pdf

from app.nucleo.excepciones import Conflicto
from app.servicios.expedientes.modelos import Expediente, ExpedienteDocumento
from app.servicios.solicitudes.modelos import Solicitud


def de_solicitud(sesion: Session, solicitud: Solicitud) -> Expediente:
    expediente = sesion.scalar(select(Expediente).where(Expediente.solicitud_id == solicitud.id))
    if expediente is None:
        raise Conflicto("La solicitud todavía no tiene expediente: primero debe tener folio.")
    return expediente


def agregar_documento(sesion: Session, expediente: Expediente, archivo_id: int, tipo: str,
                      etiqueta: str) -> None:
    if any(d.archivo_id == archivo_id for d in expediente.documentos):
        return
    expediente.documentos.append(ExpedienteDocumento(
        archivo_id=archivo_id, origen="generado", tipo=tipo, etiqueta=etiqueta))
    sesion.flush()


def agregar_pdf(sesion: Session, expediente: Expediente, nombre: str, lineas: list[str], tipo: str,
                etiqueta: str, firmas: list[tuple[str, str]] | None = None) -> int:
    """Genera un PDF sencillo y lo agrega al expediente como documento generado. Devuelve el id del archivo."""
    archivo = guardar_pdf(sesion, nombre, construir_pdf(lineas, firmas))
    agregar_documento(sesion, expediente, archivo.id, tipo, etiqueta)
    return archivo.id


def minuta_de_paso(sesion: Session, expediente: Expediente, paso: str, tipo: str, detalle: list[str],
                   responsable: str, documentos: list[str] | None = None, firmar: bool = True) -> int:
    """Cada paso del trámite deja una minuta en el expediente (2026-12-13): qué se hizo, quién y cuándo."""
    ahora = datetime.now(ZONA)
    lineas = [f"PROBOSQUE - MINUTA: {paso.upper()} (documento de demostración)",
              f"Folio: {expediente.folio}", f"Programa: {expediente.programa.nombre}",
              f"Responsable: {responsable}", f"Fecha: {ahora.strftime('%d/%m/%Y %H:%M')}", "", *detalle]
    if documentos:
        lineas += ["", "Documentos revisados o generados en este paso:", *[f"- {d}" for d in documentos]]
    return agregar_pdf(sesion, expediente, f"minuta-{tipo}-{expediente.folio}.pdf", lineas,
                       f"minuta_{tipo}", f"Minuta: {paso}",
                       [(responsable, f"Responsable · {paso}")] if firmar else None)
