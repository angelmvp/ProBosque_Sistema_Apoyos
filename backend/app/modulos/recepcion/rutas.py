from datetime import date

from fastapi import APIRouter, Depends, Response
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modulos.recepcion.esquemas import RecepcionEntrada, RevisionDocumentoEntrada
from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import AccesoDenegado, NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_alguno, requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.requisitos.servicio import checklist, faltantes
from app.servicios.seguimiento import requerimientos
from app.servicios.seguimiento.plazos import inhabiles
from app.servicios.solicitudes import formatos_llenos, servicio
from app.servicios.solicitudes.modelos import Acuse, Recepcion, Solicitud

router = APIRouter(prefix="/api/recepcion", tags=["Recepción"])
PERMISO = "solicitudes.recibir"
# Consulta en solo lectura: la Delegación y el comité (que la revisa antes de aprobarla, HU-15).
LECTURA = (PERMISO, "comite.aprobar")


def _datos_solicitud(sesion: Session, solicitud: Solicitud) -> dict:
    docs = checklist(
        sesion, solicitud.id, solicitud.programa.clave,
        (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501,
    )
    persona = solicitud.solicitante
    nombre = " ".join(filter(None, [
        persona.nombre, persona.apellido_paterno, persona.apellido_materno,
    ]))
    folio = servicio.folio_de(sesion, solicitud.id)
    acuse = sesion.scalar(select(Acuse.id).where(Acuse.solicitud_id == solicitud.id,
                                                 Acuse.tipo == "recepcion"))
    acuse_envio = sesion.scalar(select(Acuse.id).where(Acuse.solicitud_id == solicitud.id,
                                                       Acuse.tipo == "envio"))
    pendientes = servicio.pendientes_de_cumplir(sesion, solicitud)
    for documento in docs:
        if documento["url_archivo"]:
            documento["url_archivo"] = (
                f"/api/recepcion/solicitudes/{solicitud.id}/documentos/"
                f"{documento['clave']}/archivo"
            )
    return {
        "id": solicitud.id,
        "prefolio": solicitud.prefolio,
        "programa": solicitud.programa.nombre,
        "programa_clave": solicitud.programa.clave,
        "municipio": solicitud.municipio.nombre,
        "delegacion": solicitud.region.nombre,
        "estado": solicitud.estado,
        "folio": folio.valor if folio else None,
        "enviada_en": solicitud.enviada_en,
        "recibida_en": solicitud.recibida_en,
        "nombre_solicitante": nombre,
        "correo_solicitante": persona.correo,
        "datos_501": solicitud.datos_501 or {},
        "datos_502": solicitud.datos_502 or {},
        "aviso_privacidad": solicitud.aviso_privacidad,
        "documentos": docs,
        "faltantes": faltantes(
            sesion, solicitud.id, solicitud.programa.clave,
            (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501,
        ),
        "acuse_disponible": acuse is not None and servicio.acuse_recepcion_activo(),
        "acuse_recepcion_activo": servicio.acuse_recepcion_activo(),
        "acuse_envio_disponible": acuse_envio is not None,
        # El folio solo se habilita con todos los documentos obligatorios en ✓.
        "puede_generar_folio": solicitud.estado in {"enviada", "con_faltantes"} and not pendientes,
        "pendientes_revision": [item["clave"] for item in pendientes],
        "requerimiento": (requerimientos.etiqueta(requerimiento, inhabiles(sesion))
                          if (requerimiento := requerimientos.ultimo_de(sesion, solicitud.id)) else None),
    }


@router.get("/solicitudes")
def listar(programa: str | None = None, estado: str | None = None,
           municipio: str | None = None, fecha_desde: date | None = None,
           fecha_hasta: date | None = None,
           usuario: Usuario = Depends(requiere_permiso(PERMISO)),
           sesion: Session = Depends(obtener_sesion)):
    requerimientos.vencer(sesion)
    solicitudes = servicio.listar_para_recepcion(sesion, usuario)
    if programa:
        solicitudes = [s for s in solicitudes if s.programa.clave == programa]
    if estado:
        solicitudes = [s for s in solicitudes if s.estado == estado]
    if municipio:
        solicitudes = [s for s in solicitudes if municipio.casefold() in s.municipio.nombre.casefold()]
    if fecha_desde:
        solicitudes = [s for s in solicitudes if s.enviada_en and s.enviada_en.date() >= fecha_desde]
    if fecha_hasta:
        solicitudes = [s for s in solicitudes if s.enviada_en and s.enviada_en.date() <= fecha_hasta]
    return [_datos_solicitud(sesion, solicitud) for solicitud in solicitudes]


@router.get("/solicitudes/{solicitud_id}")
def detalle(solicitud_id: int, usuario: Usuario = Depends(requiere_alguno(*LECTURA)),
            sesion: Session = Depends(obtener_sesion)):
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
        raise AccesoDenegado("La solicitud no pertenece a tu delegación.")
    resultado = _datos_solicitud(sesion, solicitud)
    revision = sesion.scalar(select(Recepcion).where(Recepcion.solicitud_id == solicitud.id))
    resultado["revision"] = {"observacion": revision.observacion if revision else ""}
    return resultado


@router.get("/solicitudes/{solicitud_id}/documentos/{requisito}/archivo")
def descargar_documento(solicitud_id: int, requisito: str, descargar: bool = False,
                        usuario: Usuario = Depends(requiere_alguno(*LECTURA)),
                        sesion: Session = Depends(obtener_sesion)):
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
        raise AccesoDenegado("La solicitud no pertenece a tu delegación.")
    documento = next((item for item in _datos_solicitud(sesion, solicitud)["documentos"]
                      if item["clave"] == requisito and item["archivo_id"]), None)
    if documento is None:
        raise NoEncontrado("El documento no está disponible.")
    archivo = sesion.get(Archivo, documento["archivo_id"])
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(archivo), media_type=archivo.tipo_mime,
                        headers={"Content-Disposition": f'{disposicion}; filename="{archivo.nombre_original}"'})


def _solicitud_de_mi_delegacion(sesion: Session, solicitud_id: int, usuario: Usuario) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
        raise AccesoDenegado("La solicitud no pertenece a tu delegación.")
    return solicitud


@router.put("/solicitudes/{solicitud_id}/documentos/{requisito}/revision")
def revisar_documento(solicitud_id: int, requisito: str, entrada: RevisionDocumentoEntrada,
                      usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                      sesion: Session = Depends(obtener_sesion)):
    """✓ Cumple / ✗ No cumple por documento (el ✗ exige observación)."""
    solicitud = _solicitud_de_mi_delegacion(sesion, solicitud_id, usuario)
    servicio.revisar_documento(sesion, solicitud, usuario, requisito, entrada.resultado,
                               entrada.observacion)
    return _datos_solicitud(sesion, solicitud)


@router.post("/solicitudes/{solicitud_id}/recibir")
def recibir(solicitud_id: int, entrada: RecepcionEntrada,
            usuario: Usuario = Depends(requiere_permiso(PERMISO)),
            sesion: Session = Depends(obtener_sesion)):
    """Con todos los documentos obligatorios en ✓: folio, expediente y acuse de recepción.
    Si hay algún ✗ o falta uno: registra los documentos faltantes (sin folio ni acuse)."""
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    servicio.recibir(sesion, solicitud, usuario, observacion=entrada.observacion)
    if solicitud.estado == "con_faltantes":
        # HU-08: fecha límite en días hábiles y correo a la persona solicitante.
        requerimientos.abrir(sesion, solicitud, usuario, entrada.observacion)
    return _datos_solicitud(sesion, solicitud)


@router.post("/solicitudes/{solicitud_id}/acuse")
def acuse(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
          sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud_de_mi_delegacion(sesion, solicitud_id, usuario)
    acuse_generado = servicio.generar_acuse(sesion, solicitud, usuario)
    return {"id": acuse_generado.id, "archivo_id": acuse_generado.archivo_id,
            "url": f"/api/recepcion/solicitudes/{solicitud_id}/acuse/archivo"}


def _respuesta_acuse(sesion: Session, solicitud_id: int, tipo: str, descargar: bool):
    registro = servicio.acuse_de(sesion, solicitud_id, tipo)
    archivo = sesion.get(Archivo, registro.archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(archivo), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{archivo.nombre_original}"'})


@router.get("/solicitudes/{solicitud_id}/acuse/archivo")
def archivo_acuse(solicitud_id: int, descargar: bool = False,
                  usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                  sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud_de_mi_delegacion(sesion, solicitud_id, usuario)
    return _respuesta_acuse(sesion, solicitud.id, "recepcion", descargar)


@router.get("/solicitudes/{solicitud_id}/formatos/{clave}",
            summary="La solicitud llena en el formato oficial (fo-pb-501a o fo-pb-502, .docx)")
def formato_lleno(solicitud_id: int, clave: str,
                  usuario: Usuario = Depends(requiere_alguno(*LECTURA)),
                  sesion: Session = Depends(obtener_sesion)):
    """Los mismos formatos llenos que descarga la persona solicitante, para la Delegación."""
    solicitud = _solicitud_de_mi_delegacion(sesion, solicitud_id, usuario)
    nombre, contenido = formatos_llenos.formato_lleno(sesion, solicitud, clave)
    return Response(contenido,
                    media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"'})


@router.get("/solicitudes/{solicitud_id}/acuse-envio/archivo")
def archivo_acuse_envio(solicitud_id: int, descargar: bool = False,
                        usuario: Usuario = Depends(requiere_alguno(*LECTURA)),
                        sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud_de_mi_delegacion(sesion, solicitud_id, usuario)
    return _respuesta_acuse(sesion, solicitud.id, "envio", descargar)
