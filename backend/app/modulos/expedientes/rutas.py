"""Expedientes visibles según el rol (HU-01-CA-1) y su detalle de solo lectura."""
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.modulos.expedientes.esquemas import (
    ConvocatoriaExpedienteSalida, DocumentoExpedienteSalida, ExpedienteDetalle, ExpedienteSalida,
)
from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import usuario_actual
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.expedientes import servicio
from app.servicios.publicacion import servicio as publicaciones
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.solicitudes import formatos_llenos
from app.servicios.solicitudes.modelos import Solicitud

router = APIRouter(prefix="/api/expedientes", tags=["Expedientes"])
FORMATOS_LLENOS = (("fo-pb-501a", "Solicitud Única (FO-PB-501-A)"),
                   ("fo-pb-502", "Registro de Información (FO-PB-502)"))


@router.get("/{expediente_id}/formatos/{clave}", summary="La solicitud llena del expediente, en PDF")
def formato_lleno(expediente_id: int, clave: str, descargar: bool = False,
                  usuario: Usuario = Depends(usuario_actual),
                  sesion: Session = Depends(obtener_sesion)):
    e = servicio.obtener_visible(sesion, usuario, expediente_id)
    solicitud = sesion.get(Solicitud, e.solicitud_id) if e.solicitud_id else None
    if solicitud is None:
        raise NoEncontrado("El expediente no tiene una solicitud.")
    return formatos_llenos.formato_para_descarga(sesion, solicitud, clave, "pdf",
                                                 "attachment" if descargar else "inline")


def _resumen(e) -> ExpedienteSalida:
    return ExpedienteSalida(id=e.id, folio=e.folio, tramite=e.tramite, programa=e.programa.nombre,
                            delegacion=f"{e.region.nombre}", estado=e.estado)


@router.get("", response_model=list[ExpedienteSalida], summary="Expedientes que mi rol puede ver")
def listar(usuario: Usuario = Depends(usuario_actual), sesion: Session = Depends(obtener_sesion)):
    return [_resumen(e) for e in servicio.listar_visibles(sesion, usuario)]


@router.get("/{expediente_id}", response_model=ExpedienteDetalle,
            summary="Detalle de solo lectura de un expediente")
def detalle(expediente_id: int, usuario: Usuario = Depends(usuario_actual),
            sesion: Session = Depends(obtener_sesion)):
    e = servicio.obtener_visible(sesion, usuario, expediente_id)
    solicitud = sesion.get(Solicitud, e.solicitud_id) if e.solicitud_id else None
    convocatoria = sesion.get(Publicacion, e.publicacion_id) if e.publicacion_id else None
    documentos = []
    for d in e.documentos:
        archivo = sesion.get(Archivo, d.archivo_id)
        documentos.append(DocumentoExpedienteSalida(
            id=d.id, origen=d.origen, tipo=d.tipo, etiqueta=d.etiqueta,
            nombre_original=archivo.nombre_original,
            url=f"/api/expedientes/{e.id}/documentos/{d.id}/archivo"))
    if solicitud:
        # La solicitud llena en PDF: se arma al consultarla (ids negativos, no son filas del expediente).
        for numero, (clave, etiqueta) in enumerate(FORMATOS_LLENOS, start=1):
            documentos.append(DocumentoExpedienteSalida(
                id=-numero, origen="generado", tipo=clave, etiqueta=etiqueta,
                nombre_original=f"{clave}_{e.folio}.pdf",
                url=f"/api/expedientes/{e.id}/formatos/{clave}"))
    persona = solicitud.solicitante if solicitud else None
    return ExpedienteDetalle(
        **_resumen(e).model_dump(), prefolio=solicitud.prefolio if solicitud else None,
        solicitud_id=e.solicitud_id,
        solicitante=" ".join(filter(None, [persona.nombre, persona.apellido_paterno,
                                           persona.apellido_materno])) if persona else "",
        municipio=solicitud.municipio.nombre if solicitud else "",
        creado_en=e.creado_en.isoformat() if e.creado_en else "",
        # El estado de la convocatoria se calcula al consultar (vigente, histórica…).
        convocatoria=ConvocatoriaExpedienteSalida(
            id=convocatoria.id, titulo=convocatoria.titulo,
            vigencia_inicio=convocatoria.vigencia_inicio.isoformat(),
            vigencia_fin=convocatoria.vigencia_fin.isoformat(),
            estado=publicaciones.estado_de(convocatoria)) if convocatoria else None,
        documentos=documentos)


@router.get("/{expediente_id}/documentos/{documento_id}/archivo")
def archivo_documento(expediente_id: int, documento_id: int, descargar: bool = False,
                      usuario: Usuario = Depends(usuario_actual),
                      sesion: Session = Depends(obtener_sesion)):
    e = servicio.obtener_visible(sesion, usuario, expediente_id)
    documento = next((d for d in e.documentos if d.id == documento_id), None)
    if documento is None:
        raise NoEncontrado("El documento no existe en el expediente.")
    archivo = sesion.get(Archivo, documento.archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(archivo), media_type=archivo.tipo_mime,
                        headers={"Content-Disposition": f'{disposicion}; filename="{archivo.nombre_original}"'})
