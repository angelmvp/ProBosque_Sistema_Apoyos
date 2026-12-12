"""HU-12: dictamen jurídico de las solicitudes con dictamen técnico favorable."""
from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.modulos.juridico.esquemas import DictamenJuridicoEntrada
from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.juridico import servicio
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud

router = APIRouter(prefix="/api/juridico", tags=["HU-12 Dictamen jurídico"])
VER, DICTAMINAR = "juridico.ver", "juridico.dictaminar"


def _solicitud(sesion: Session, solicitud_id: int) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    return solicitud


def _detalle(sesion: Session, solicitud: Solicitud) -> dict:
    folio = solicitudes.folio_de(sesion, solicitud.id)
    dictamen = servicio.obtener(sesion, solicitud.id)
    return {"solicitud_id": solicitud.id, "folio": folio.valor if folio else None,
            "programa": solicitud.programa.nombre, "municipio": solicitud.municipio.nombre,
            "estado_solicitud": solicitud.estado, "contexto": servicio.contexto(sesion, solicitud),
            "dictamen": servicio.a_dict(dictamen) or servicio.sugerido(sesion, solicitud)}


@router.get("/pendientes", summary="Bandeja: solicitudes con dictamen técnico favorable")
def bandeja(_usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    filas = []
    for solicitud in servicio.pendientes(sesion):
        dictamen = servicio.obtener(sesion, solicitud.id)
        folio = solicitudes.folio_de(sesion, solicitud.id)
        filas.append({"solicitud_id": solicitud.id, "folio": folio.valor if folio else None,
                      "programa": solicitud.programa.nombre, "municipio": solicitud.municipio.nombre,
                      "en_listado_incumplidos": servicio.marcas_de_oficio(sesion, solicitud)[
                          "en_listado_incumplidos"],
                      "estado": dictamen.estado if dictamen else "sin_dictamen"})
    return {"pendientes": filas}


@router.get("/emitidos", summary="Dictámenes jurídicos ya emitidos")
def emitidos(_usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    filas = []
    for dictamen in servicio.emitidos(sesion):
        solicitud = _solicitud(sesion, dictamen.solicitud_id)
        folio = solicitudes.folio_de(sesion, solicitud.id)
        filas.append({"solicitud_id": solicitud.id, "folio": folio.valor if folio else None,
                      "programa": solicitud.programa.nombre, "municipio": solicitud.municipio.nombre,
                      "resultado": dictamen.resultado, "sancion_profepa": dictamen.sancion_profepa,
                      "emitido_en": dictamen.emitido_en, "estado_solicitud": solicitud.estado})
    return {"emitidos": filas}


@router.get("/solicitudes/{solicitud_id}", summary="Contexto y dictamen (o sugerencia con las marcas de oficio)")
def detalle(solicitud_id: int, _usuario=Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    return _detalle(sesion, _solicitud(sesion, solicitud_id))


@router.put("/solicitudes/{solicitud_id}", summary="Guarda el dictamen jurídico como borrador")
def borrador(solicitud_id: int, entrada: DictamenJuridicoEntrada,
             usuario: Usuario = Depends(requiere_permiso(DICTAMINAR)),
             sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id)
    servicio.guardar_borrador(sesion, solicitud, usuario, entrada.model_dump())
    return _detalle(sesion, solicitud)


@router.post("/solicitudes/{solicitud_id}/emitir", summary="Emite el dictamen jurídico")
def emitir(solicitud_id: int, entrada: DictamenJuridicoEntrada,
           usuario: Usuario = Depends(requiere_permiso(DICTAMINAR)),
           sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id)
    servicio.emitir(sesion, solicitud, usuario, entrada.model_dump())
    return _detalle(sesion, solicitud)


@router.get("/solicitudes/{solicitud_id}/archivo", summary="PDF del dictamen emitido")
def archivo(solicitud_id: int, descargar: bool = False, _usuario=Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    dictamen = servicio.obtener(sesion, solicitud_id)
    if dictamen is None or not dictamen.archivo_id:
        raise NoEncontrado("El dictamen jurídico todavía no fue emitido.")
    registro = sesion.get(Archivo, dictamen.archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})


@router.get("/solicitudes/{solicitud_id}/documentos/{clave}/archivo",
            summary="Documento legal del expediente, para revisarlo junto al dictamen")
def documento_legal(solicitud_id: int, clave: str, descargar: bool = False,
                    _usuario=Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id)
    documento = next((d for d in servicio.documentos_legales(sesion, solicitud)
                      if d["clave"] == clave and d["archivo_id"]), None)
    if documento is None:
        raise NoEncontrado("El documento no está disponible.")
    registro = sesion.get(Archivo, documento["archivo_id"])
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type=registro.tipo_mime,
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})
