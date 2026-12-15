"""HU-20 (informe final de CC) y HU-21 (verificación en campo y minuta)."""
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modulos.cumplimiento.esquemas import ResolucionEntregable, VerificacionEntrada
from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_alguno, requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.contratos.modelos import Contrato
from app.servicios.cumplimiento import servicio
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.resumen import exigir_region, obtener_solicitud

router = APIRouter(prefix="/api", tags=["HU-20 y HU-21 Informe final y verificación"])
VERIFICAR = "cumplimiento.verificar"
VISITAR = "cumplimiento.visitar"
PROPIAS = "solicitudes.gestionar_propias"


@router.post("/solicitudes/{solicitud_id}/informe-final", status_code=201,
             summary="La persona beneficiaria de CC entrega el informe final con evidencias")
def entregar_informe(solicitud_id: int, informe: UploadFile = File(...), evidencias: list[UploadFile] = File(default=[]),
                     usuario: Usuario = Depends(requiere_permiso(PROPIAS)), sesion: Session = Depends(obtener_sesion)):
    servicio.entregar_informe(sesion, solicitud_id, usuario, (informe.filename or "informe-final.pdf", informe.file.read()),
                              [(e.filename or "evidencia", e.file.read()) for e in evidencias])
    return servicio.informe_dict(sesion, solicitud_id)


@router.get("/solicitudes/{solicitud_id}/informe-final", summary="Estado de mi informe final")
def consultar_informe(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
                      sesion: Session = Depends(obtener_sesion)):
    solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    return servicio.informe_dict(sesion, solicitud_id)


@router.get("/solicitudes/{solicitud_id}/informe-final/archivos/{archivo_id}",
            summary="PDF de mi informe final o una de sus fotos (visor de la persona beneficiaria)")
def mi_archivo_del_informe(solicitud_id: int, archivo_id: int, descargar: bool = False,
                           usuario: Usuario = Depends(requiere_permiso(PROPIAS)), sesion: Session = Depends(obtener_sesion)):
    solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    registro = servicio.archivo_del_informe(sesion, solicitud_id, archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type=registro.tipo_mime,
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})


@router.get("/solicitudes/{solicitud_id}/entregables", summary="HU-58: mis entregables de MFS")
def mis_entregables(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
                    sesion: Session = Depends(obtener_sesion)):
    return servicio.entregables_dict(sesion, solicitud_id, usuario)


@router.post("/solicitudes/{solicitud_id}/entregables", status_code=201, summary="HU-58: envío la bitácora o resolutivo")
def enviar_entregable(solicitud_id: int, modalidad: int = Form(...), archivo: UploadFile = File(...),
                      usuario: Usuario = Depends(requiere_permiso(PROPIAS)), sesion: Session = Depends(obtener_sesion)):
    servicio.entregar_entregable(sesion, solicitud_id, usuario, modalidad,
                                 (archivo.filename or "bitacora.pdf", archivo.file.read()))
    return servicio.entregables_dict(sesion, solicitud_id, usuario)


@router.post("/cumplimiento/solicitudes/{solicitud_id}/entregable",
             summary="La Delegación acepta o devuelve el entregable de MFS")
def resolver_entregable(solicitud_id: int, entrada: ResolucionEntregable,
                        usuario: Usuario = Depends(requiere_permiso(VERIFICAR)),
                        sesion: Session = Depends(obtener_sesion)):
    verificacion = servicio.resolver_entregable(sesion, solicitud_id, usuario, entrada.aceptar, entrada.observaciones)
    return {"verificacion": servicio.verificacion_dict(verificacion) if verificacion else None}


@router.get("/cumplimiento/pendientes", summary="Solicitudes contratadas por verificar")
def pendientes(usuario: Usuario = Depends(requiere_alguno(VERIFICAR, VISITAR)), sesion: Session = Depends(obtener_sesion)):
    return {"solicitudes": servicio.pendientes(sesion, usuario)}


@router.post("/cumplimiento/solicitudes/{solicitud_id}/visita", status_code=201,
             summary="Etapa 1: el técnico de campo registra su visita, el reporte y la evidencia")
def registrar_visita(solicitud_id: int, porcentaje_cumplimiento: str = Form(..., max_length=10),
                     observaciones: str = Form("", max_length=4000), evidencias: list[UploadFile] = File(default=[]),
                     usuario: Usuario = Depends(requiere_permiso(VISITAR)), sesion: Session = Depends(obtener_sesion)):
    visita = servicio.registrar_visita(sesion, solicitud_id, usuario, porcentaje_cumplimiento, observaciones,
                                       [(e.filename or "evidencia", e.file.read()) for e in evidencias])
    return servicio.visita_dict(visita, sesion)


@router.post("/cumplimiento/solicitudes/{solicitud_id}/verificacion", status_code=201,
             summary="Registra la verificación en campo y emite la minuta")
def verificar(solicitud_id: int, entrada: VerificacionEntrada, usuario: Usuario = Depends(requiere_permiso(VERIFICAR)),
              sesion: Session = Depends(obtener_sesion)):
    verificacion = servicio.verificar(sesion, solicitud_id, usuario, entrada.porcentaje_cumplimiento,
                                      entrada.observaciones)
    return servicio.verificacion_dict(verificacion)


@router.get("/cumplimiento/solicitudes/{solicitud_id}", summary="Última verificación de la solicitud")
def consultar(solicitud_id: int, usuario: Usuario = Depends(requiere_alguno(VERIFICAR, VISITAR)),
              sesion: Session = Depends(obtener_sesion)):
    solicitud = obtener_solicitud(sesion, solicitud_id)
    exigir_region(usuario, solicitud)
    verificacion = servicio.verificacion_de(sesion, solicitud_id)
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud_id))
    return {"programa_clave": solicitud.programa.clave,
            "actividades": contrato.actividades if contrato else "",
            "verificacion": servicio.verificacion_dict(verificacion) if verificacion else None,
            "visita": servicio.visita_dict(servicio.visita_de(sesion, solicitud_id), sesion)}


@router.get("/cumplimiento/solicitudes/{solicitud_id}/visita/archivos/{archivo_id}",
            summary="Foto de la visita del técnico de campo")
def archivo_de_la_visita(solicitud_id: int, archivo_id: int, descargar: bool = False,
                         usuario: Usuario = Depends(requiere_alguno(VERIFICAR, VISITAR)),
                         sesion: Session = Depends(obtener_sesion)):
    exigir_region(usuario, obtener_solicitud(sesion, solicitud_id))
    registro = servicio.archivo_de_la_visita(sesion, solicitud_id, archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type=registro.tipo_mime,
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})


@router.get("/cumplimiento/solicitudes/{solicitud_id}/informe",
            summary="Informe de actividades (HU-20) que revisa la Delegación al verificar")
def informe_para_verificar(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(VERIFICAR)),
                           sesion: Session = Depends(obtener_sesion)):
    exigir_region(usuario, obtener_solicitud(sesion, solicitud_id))
    return {"informe": servicio.informe_para_verificar(sesion, solicitud_id)}


@router.get("/cumplimiento/solicitudes/{solicitud_id}/informe/archivos/{archivo_id}",
            summary="PDF del informe o una evidencia, para la Delegación")
def archivo_del_informe(solicitud_id: int, archivo_id: int, descargar: bool = False,
                        usuario: Usuario = Depends(requiere_permiso(VERIFICAR)), sesion: Session = Depends(obtener_sesion)):
    exigir_region(usuario, obtener_solicitud(sesion, solicitud_id))
    registro = servicio.archivo_del_informe(sesion, solicitud_id, archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type=registro.tipo_mime,
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})


def _pdf_inline(registro: Archivo | None, descargar: bool, mensaje: str) -> FileResponse:
    if registro is None:
        raise NoEncontrado(mensaje)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})


@router.get("/cumplimiento/solicitudes/{solicitud_id}/contrato",
            summary="PDF del contrato (firmado si existe) para consultarlo al verificar")
def contrato_pdf(solicitud_id: int, descargar: bool = False, usuario: Usuario = Depends(requiere_alguno(VERIFICAR, VISITAR)),
                 sesion: Session = Depends(obtener_sesion)):
    exigir_region(usuario, obtener_solicitud(sesion, solicitud_id))
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud_id))
    archivo_id = (contrato.archivo_firmado_id or contrato.archivo_id) if contrato else None
    return _pdf_inline(sesion.get(Archivo, archivo_id) if archivo_id else None, descargar, "La solicitud no tiene contrato en PDF.")


@router.get("/cumplimiento/solicitudes/{solicitud_id}/visita/minuta",
            summary="Minuta (acuse) PDF que generó el técnico de campo al registrar su visita")
def minuta_de_la_visita(solicitud_id: int, descargar: bool = False,
                        usuario: Usuario = Depends(requiere_alguno(VERIFICAR, VISITAR)), sesion: Session = Depends(obtener_sesion)):
    exigir_region(usuario, obtener_solicitud(sesion, solicitud_id))
    visita = servicio.visita_de(sesion, solicitud_id)
    archivo_id = visita.acuse_archivo_id if visita else None
    return _pdf_inline(sesion.get(Archivo, archivo_id) if archivo_id else None, descargar, "La visita todavía no tiene minuta.")


@router.get("/cumplimiento/solicitudes/{solicitud_id}/minuta", summary="Minuta PDF de la verificación")
def minuta(solicitud_id: int, descargar: bool = False, usuario: Usuario = Depends(requiere_permiso(VERIFICAR)),
           sesion: Session = Depends(obtener_sesion)):
    exigir_region(usuario, obtener_solicitud(sesion, solicitud_id))
    registro = sesion.get(Archivo, servicio.minuta_archivo_id(sesion, solicitud_id))
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})
