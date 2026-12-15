"""HU-23 y HU-24: solicitud de pago (Dirección) y registro del pago (Finanzas)."""
from fastapi import APIRouter, Depends, Response
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.modulos.pagos.esquemas import PagoEntrada
from app.nucleo.base_datos import obtener_sesion
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.pagos import servicio

router = APIRouter(prefix="/api/pagos", tags=["HU-23 y HU-24 Pagos"])
VER = "pagos.ver"
SOLICITAR = "pagos.solicitar"
REGISTRAR = "pagos.registrar"
PROPIAS = "solicitudes.gestionar_propias"


@router.get("", summary="Ministraciones por solicitar y solicitudes de pago")
def bandeja(_usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    return servicio.bandeja(sesion)


@router.get("/nomina", summary="Pagos elegibles en orden FIFO y los que quedan fuera con su motivo")
def nomina(_usuario=Depends(requiere_permiso(REGISTRAR)), sesion: Session = Depends(obtener_sesion)):
    return servicio.nomina(sesion)


@router.post("/nomina/procesar", summary="Paga por transferencia el lote de pagos elegibles")
def procesar_nomina(usuario: Usuario = Depends(requiere_permiso(REGISTRAR)), sesion: Session = Depends(obtener_sesion)):
    return servicio.procesar_nomina(sesion, usuario)


@router.post("/solicitudes/{solicitud_pago_id}/confirmar-recepcion",
             summary="La persona beneficiaria confirma que recibió el pago y obtiene su acuse")
def confirmar_recepcion(solicitud_pago_id: int, usuario: Usuario = Depends(requiere_permiso(PROPIAS)),
                        sesion: Session = Depends(obtener_sesion)):
    return servicio.confirmar_recepcion(sesion, solicitud_pago_id, usuario)


@router.get("/solicitudes/{solicitud_pago_id}/acuse-recepcion", summary="PDF del acuse de recepción del pago")
def acuse_recepcion(solicitud_pago_id: int, descargar: bool = False,
                    usuario: Usuario = Depends(requiere_permiso(PROPIAS)), sesion: Session = Depends(obtener_sesion)):
    contenido, nombre = servicio.acuse_recepcion_pdf(sesion, solicitud_pago_id, usuario)
    disposicion = "attachment" if descargar else "inline"
    return Response(contenido, media_type="application/pdf",
                    headers={"Content-Disposition": f'{disposicion}; filename="{nombre}"'})


@router.post("/vencidas/procesar", summary="Marca las solicitudes de pago con plazo vencido")
def procesar_vencidas(_usuario=Depends(requiere_permiso(REGISTRAR)), sesion: Session = Depends(obtener_sesion)):
    marcadas = servicio.vencer(sesion)
    return {"vencidas": [{"id": p.id, "solicitud_id": p.solicitud_id} for p in marcadas]}


@router.post("/ministraciones/{ministracion_id}/solicitar", status_code=201,
             summary="Genera la solicitud de pago de una ministración")
def solicitar(ministracion_id: int, usuario: Usuario = Depends(requiere_permiso(SOLICITAR)),
              sesion: Session = Depends(obtener_sesion)):
    return servicio.detalle(sesion, servicio.solicitar(sesion, ministracion_id, usuario).id)


@router.post("/solicitudes/{solicitud_pago_id}/pagar", summary="Registra el pago (cheque)")
def pagar(solicitud_pago_id: int, entrada: PagoEntrada, usuario: Usuario = Depends(requiere_permiso(REGISTRAR)),
          sesion: Session = Depends(obtener_sesion)):
    servicio.pagar(sesion, solicitud_pago_id, usuario, entrada.model_dump())
    return servicio.detalle(sesion, solicitud_pago_id)


@router.get("/solicitudes/{solicitud_pago_id}", summary="Detalle de una solicitud de pago")
def detalle(solicitud_pago_id: int, _usuario=Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    return servicio.detalle(sesion, solicitud_pago_id)


@router.get("/solicitudes/{solicitud_pago_id}/oficio", summary="Oficio PDF de la solicitud de pago")
def oficio(solicitud_pago_id: int, descargar: bool = False, _usuario=Depends(requiere_permiso(VER)),
           sesion: Session = Depends(obtener_sesion)):
    registro = sesion.get(Archivo, servicio.oficio_archivo_id(sesion, solicitud_pago_id))
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})
