"""HU-17 y HU-18: contrato (Dirección), revisión (Unidad Jurídica) y firma (persona beneficiaria y Delegación)."""
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modulos.contratos.esquemas import ContratoEntrada, ObservacionEntrada, ValidacionFirmaEntrada
from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.contratos import clabe, servicio
from app.servicios.requisitos.modelos import DocumentoSolicitud, Requisito
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.resumen import exigir_region

router = APIRouter(prefix="/api/contratos", tags=["HU-17, HU-18 y HU-19 Contratos, firma y datos bancarios"])
VER = "contratos.ver"
ELABORAR = "contratos.elaborar"
REVISAR = "contratos.revisar"
VALIDAR_FIRMA = "contratos.validar_firma"
PROPIAS = "solicitudes.gestionar_propias"


def _pdf(sesion: Session, archivo_id: int | None, descargar: bool, mensaje: str) -> FileResponse:
    if not archivo_id:
        raise NoEncontrado(mensaje)
    registro = sesion.get(Archivo, archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})


def _con_alcance(sesion: Session, usuario: Usuario, contrato_id: int):
    contrato = servicio.obtener(sesion, contrato_id)
    exigir_region(usuario, servicio.obtener_solicitud(sesion, contrato.solicitud_id))
    return contrato


@router.get("", summary="Bandeja de contratos y solicitudes aprobadas sin contrato")
def bandeja(usuario: Usuario = Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return servicio.bandeja(sesion, usuario)


@router.post("/vencidos/procesar", summary="Procesa los plazos de firma vencidos (baja)")
def procesar_vencidos(usuario: Usuario = Depends(requiere_permiso(VALIDAR_FIRMA)),
                      sesion: Session = Depends(obtener_sesion)):
    afectadas = servicio.vencer(sesion, region_id=usuario.region_id)
    return {"bajas": [{"solicitud_id": s.id, "estado": s.estado} for s in afectadas]}


@router.post("/solicitudes/{solicitud_id}", status_code=201, summary="Elabora el contrato de una solicitud aprobada")
def crear(solicitud_id: int, entrada: ContratoEntrada, usuario: Usuario = Depends(requiere_permiso(ELABORAR)),
          sesion: Session = Depends(obtener_sesion)):
    return servicio.a_dict(sesion, servicio.crear(sesion, solicitud_id, usuario, entrada.actividades,
                                                 entrada.otras))


@router.get("/mio/{solicitud_id}", summary="Mi contrato, una vez liberado para firma")
def mio(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
        sesion: Session = Depends(obtener_sesion)):
    solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    contrato = servicio.de_solicitud(sesion, solicitud_id)
    if contrato is None or contrato.estado in ("borrador", "en_revision", "observado"):
        raise NoEncontrado("Todavía no hay un contrato liberado para esta solicitud.")
    return servicio.a_dict(sesion, contrato)


@router.get("/mio/{solicitud_id}/archivo", summary="PDF del contrato para firmarlo")
def mio_archivo(solicitud_id: int, descargar: bool = False, usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
                sesion: Session = Depends(obtener_sesion)):
    solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    contrato = servicio.de_solicitud(sesion, solicitud_id)
    if contrato is None or contrato.estado in ("borrador", "en_revision", "observado"):
        raise NoEncontrado("Todavía no hay un contrato liberado para esta solicitud.")
    return _pdf(sesion, contrato.archivo_id, descargar, "El contrato no tiene PDF.")


@router.get("/mio/{solicitud_id}/archivo-firmado", summary="El contrato firmado que subió la persona beneficiaria")
def mio_archivo_firmado(solicitud_id: int, descargar: bool = False, usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
                        sesion: Session = Depends(obtener_sesion)):
    solicitudes.exigir_propietario(sesion, solicitud_id, usuario)
    contrato = servicio.de_solicitud(sesion, solicitud_id)
    if contrato is None or contrato.estado in ("borrador", "en_revision", "observado"):
        raise NoEncontrado("Todavía no hay un contrato liberado para esta solicitud.")
    return _pdf(sesion, contrato.archivo_firmado_id, descargar, "Todavía no subes el contrato firmado.")


@router.get("/mio/{solicitud_id}/datos-bancarios", summary="Mis datos bancarios (CLABE enmascarada)")
def mis_datos_bancarios(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
                        sesion: Session = Depends(obtener_sesion)):
    return clabe.propia(sesion, solicitud_id, usuario)


@router.put("/mio/{solicitud_id}/datos-bancarios",
            summary="La persona beneficiaria registra o corrige su CLABE (con el contrato firmado)")
def guardar_datos_bancarios(solicitud_id: int, titular: str = Form(""), banco: str = Form(""), clabe_interbancaria: str = Form("", alias="clabe"),
                            caratula: UploadFile | None = File(default=None),
                            usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
                            sesion: Session = Depends(obtener_sesion)):
    archivo = (caratula.filename or "caratula", caratula.file.read()) if caratula is not None and caratula.filename else None
    clabe.guardar(sesion, solicitud_id, usuario, titular, banco, clabe_interbancaria, archivo)
    return clabe.propia(sesion, solicitud_id, usuario)


@router.get("/{contrato_id}", summary="Detalle de un contrato")
def detalle(contrato_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    return servicio.a_dict(sesion, _con_alcance(sesion, usuario, contrato_id))


@router.put("/{contrato_id}", summary="Edita las actividades (borrador u observado)")
def editar(contrato_id: int, entrada: ContratoEntrada, usuario: Usuario = Depends(requiere_permiso(ELABORAR)),
           sesion: Session = Depends(obtener_sesion)):
    contrato = servicio.obtener(sesion, contrato_id)
    return servicio.a_dict(sesion, servicio.editar(sesion, contrato, usuario, entrada.actividades, entrada.otras))


@router.post("/{contrato_id}/enviar", summary="Envía el contrato a revisión jurídica")
def enviar(contrato_id: int, usuario: Usuario = Depends(requiere_permiso(ELABORAR)),
           sesion: Session = Depends(obtener_sesion)):
    return servicio.a_dict(sesion, servicio.enviar(sesion, servicio.obtener(sesion, contrato_id), usuario))


@router.post("/{contrato_id}/liberar", summary="La Unidad Jurídica libera el contrato para firma")
def liberar(contrato_id: int, usuario: Usuario = Depends(requiere_permiso(REVISAR)),
            sesion: Session = Depends(obtener_sesion)):
    return servicio.a_dict(sesion, servicio.liberar(sesion, servicio.obtener(sesion, contrato_id), usuario))


@router.post("/{contrato_id}/observar", summary="La Unidad Jurídica observa el contrato")
def observar(contrato_id: int, entrada: ObservacionEntrada, usuario: Usuario = Depends(requiere_permiso(REVISAR)),
             sesion: Session = Depends(obtener_sesion)):
    contrato = servicio.obtener(sesion, contrato_id)
    return servicio.a_dict(sesion, servicio.observar(sesion, contrato, usuario, entrada.observaciones))


@router.post("/{contrato_id}/firmado", summary="La persona beneficiaria sube el contrato firmado (PDF)")
def firmado(contrato_id: int, archivo: UploadFile = File(...), usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
            sesion: Session = Depends(obtener_sesion)):
    contrato = servicio.obtener(sesion, contrato_id)
    contrato = servicio.subir_firmado(sesion, contrato, usuario, archivo.filename or "contrato-firmado.pdf",
                                      archivo.file.read())
    return servicio.a_dict(sesion, contrato)


@router.post("/{contrato_id}/firmar", summary="La persona beneficiaria firma con un botón; el sistema incrusta la firma")
def firmar(contrato_id: int, usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
           sesion: Session = Depends(obtener_sesion)):
    return servicio.a_dict(sesion, servicio.firmar(sesion, servicio.obtener(sesion, contrato_id), usuario))


@router.post("/{contrato_id}/validar-firma", summary="La Delegación acepta o rechaza el contrato firmado")
def validar_firma(contrato_id: int, entrada: ValidacionFirmaEntrada,
                  usuario: Usuario = Depends(requiere_permiso(VALIDAR_FIRMA)),
                  sesion: Session = Depends(obtener_sesion)):
    contrato = servicio.obtener(sesion, contrato_id)
    return servicio.a_dict(sesion, servicio.validar_firma(sesion, contrato, usuario, entrada.aceptar, entrada.motivo))


@router.get("/{contrato_id}/archivo", summary="PDF del contrato")
def archivo(contrato_id: int, descargar: bool = False, usuario: Usuario = Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    return _pdf(sesion, _con_alcance(sesion, usuario, contrato_id).archivo_id, descargar, "El contrato no tiene PDF.")


@router.get("/{contrato_id}/ptrfi", summary="Proyecto PTRFI que la persona entregó con su solicitud (solo RHF)")
def ptrfi(contrato_id: int, descargar: bool = False, usuario: Usuario = Depends(requiere_permiso(VER)),
          sesion: Session = Depends(obtener_sesion)):
    contrato = _con_alcance(sesion, usuario, contrato_id)
    registro = sesion.scalar(select(DocumentoSolicitud).join(Requisito).where(
        DocumentoSolicitud.solicitud_id == contrato.solicitud_id, Requisito.clave == "proyecto_rhf"))
    return _pdf(sesion, registro.archivo_id if registro else None, descargar,
                "La solicitud no tiene proyecto PTRFI.")


@router.get("/{contrato_id}/archivo-firmado", summary="PDF del contrato firmado")
def archivo_firmado(contrato_id: int, descargar: bool = False, usuario: Usuario = Depends(requiere_permiso(VER)),
                    sesion: Session = Depends(obtener_sesion)):
    return _pdf(sesion, _con_alcance(sesion, usuario, contrato_id).archivo_firmado_id, descargar,
                "Todavía no hay contrato firmado.")
