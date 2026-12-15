from fastapi import APIRouter, Depends, File, Form, Response, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modulos.solicitudes.esquemas import FormularioSolicitud, SolicitudCrear, SolicitudSalida
from app.nucleo.base_datos import obtener_sesion
from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.excepciones import DatosInvalidos, NoEncontrado
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.requisitos.modelos import ConceptoSuperficie, DocumentoSolicitud, Requisito
from app.servicios.publicacion import servicio as publicaciones
from app.servicios.requisitos.servicio import anios_previos, checklist, faltantes, nombre_concepto
from app.servicios.solicitudes import autollenado, formatos_llenos
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.solicitudes.modelos import Acuse, Recepcion
from app.servicios.catalogo import servicio as catalogo
from app.servicios.contratos.modelos import Contrato
from app.servicios.consulta import servicio as consulta
from app.servicios.seguimiento import requerimientos
from app.servicios.solicitudes import servicio

router = APIRouter(prefix="/api/solicitudes", tags=["Solicitudes"])
PERMISO = "solicitudes.gestionar_propias"


def _salida(sesion: Session, solicitud) -> SolicitudSalida:
    folio = servicio.folio_de(sesion, solicitud.id)
    persona = solicitud.solicitante
    nombre = " ".join(filter(None, [
        persona.nombre, persona.apellido_paterno, persona.apellido_materno,
    ]))
    acuse_disponible = sesion.scalar(select(Acuse.id).where(Acuse.solicitud_id == solicitud.id,
                                                              Acuse.tipo == "recepcion"))
    recepcion = sesion.scalar(select(Recepcion).where(Recepcion.solicitud_id == solicitud.id))
    acuse_envio = sesion.scalar(select(Acuse.id).where(Acuse.solicitud_id == solicitud.id,
                                                         Acuse.tipo == "envio"))
    convocatoria = servicio.convocatoria_de(sesion, solicitud)
    anio = servicio.anio_convocatoria(sesion, solicitud)
    contrato = sesion.scalar(select(Contrato).where(Contrato.solicitud_id == solicitud.id))
    estado_contrato = contrato.estado if contrato else None
    if estado_contrato in ("borrador", "en_revision", "observado"):
        estado_contrato = None  # la persona solo ve el contrato liberado para firma
    firma_rechazada = estado_contrato == "liberado" and bool(contrato.motivo_rechazo_firma)
    return SolicitudSalida(id=solicitud.id, prefolio=solicitud.prefolio,
                           programa=solicitud.programa.nombre,
                           programa_clave=solicitud.programa.clave,
                           municipio=solicitud.municipio.nombre, delegacion=solicitud.region.nombre,
                           estado=solicitud.estado, creada_en=solicitud.creada_en,
                           enviada_en=solicitud.enviada_en, recibida_en=solicitud.recibida_en,
                           folio=folio.valor if folio else None,
                           faltantes=faltantes(
                               sesion, solicitud.id, solicitud.programa.clave,
                               (solicitud.datos_501 or {}).get("tipo_persona", ""),
                               solicitud.datos_501,
                           ),
                           datos_501=solicitud.datos_501 or {},
                           datos_502=solicitud.datos_502 or {},
                           aviso_privacidad=solicitud.aviso_privacidad,
                           nombre_solicitante=nombre, correo_solicitante=persona.correo,
                           acuse_disponible=acuse_disponible is not None and servicio.acuse_recepcion_activo(),
                           acuse_envio_disponible=acuse_envio is not None,
                           descarga_word_activa=obtener_configuracion().descarga_word_activa,
                           estado_contrato=estado_contrato, firma_rechazada=firma_rechazada,
                           observacion_recepcion=recepcion.observacion if recepcion else "",
                           anio_convocatoria=anio, anios_refrendo=anios_previos(anio),
                           convocatoria=({
                               "id": convocatoria.id, "titulo": convocatoria.titulo,
                               "vigencia_inicio": convocatoria.vigencia_inicio.isoformat(),
                               "vigencia_fin": convocatoria.vigencia_fin.isoformat(),
                           } if convocatoria else None))


@router.get("", response_model=list[SolicitudSalida])
def listar(usuario: Usuario = Depends(requiere_permiso(PERMISO)),
           sesion: Session = Depends(obtener_sesion)):
    return [_salida(sesion, item) for item in servicio.listar_propias(sesion, usuario)]


@router.get("/catalogos/programas")
def programas(usuario: Usuario = Depends(requiere_permiso(PERMISO)),
              sesion: Session = Depends(obtener_sesion)):
    return [{"id": programa.id, "clave": programa.clave, "nombre": programa.nombre,
             "convocatoria_vigente": publicaciones.convocatoria_vigente(sesion, programa.id) is not None}
            for programa in catalogo.listar_programas(sesion) if programa.solicitud_en_linea]


@router.get("/configuracion")
def configuracion(usuario: Usuario = Depends(requiere_permiso(PERMISO))):
    """Banderas de la interfaz. `autollenado` solo es true en desarrollo (HABILITAR_AUTOLLENADO)."""
    return {"autollenado": obtener_configuracion().habilitar_autollenado}


@router.get("/borrador")
def borrador_activo(usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                    sesion: Session = Depends(obtener_sesion)):
    """El borrador en curso de la persona, si existe (para «Continuar mi borrador»)."""
    borrador = servicio.borrador_de(sesion, usuario)
    return {"id": borrador.id, "prefolio": borrador.prefolio} if borrador else None


@router.get("/catalogos/municipios")
def municipios(usuario: Usuario = Depends(requiere_permiso(PERMISO)),
               sesion: Session = Depends(obtener_sesion)):
    return [{"id": municipio.id, "nombre": municipio.nombre, "region_id": municipio.region_id}
            for municipio in catalogo.listar_municipios(sesion)]


@router.get("/catalogos/codigos-postales/{codigo_postal}",
            summary="Entidad, municipio y asentamientos de un código postal (catálogo SEPOMEX)")
def codigo_postal(codigo_postal: str, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                  sesion: Session = Depends(obtener_sesion)):
    encontrado = catalogo.buscar_codigo_postal(sesion, codigo_postal)
    if encontrado is None:
        raise NoEncontrado("El código postal no está en el catálogo de SEPOMEX.")
    return encontrado


@router.get("/catalogos/conceptos")
def conceptos(programa: str, anio: int | None = None, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
              sesion: Session = Depends(obtener_sesion)):
    return [{
        "clave": concepto.clave, "nombre": nombre_concepto(concepto.clave, concepto.nombre, anio),
        "orden": concepto.orden,
    } for concepto in sesion.scalars(
        select(ConceptoSuperficie).where(ConceptoSuperficie.programa_clave == programa)
        .order_by(ConceptoSuperficie.orden)
    )]


@router.get("/resultado", summary="HU-28: resultado de mi solicitud, consultado por folio")
def resultado(folio: str = "", usuario: Usuario = Depends(requiere_permiso(PERMISO)),
              sesion: Session = Depends(obtener_sesion)):
    return consulta.consultar(sesion, usuario, folio)


@router.post("", response_model=SolicitudSalida, status_code=201)
def crear(entrada: SolicitudCrear, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
          sesion: Session = Depends(obtener_sesion)):
    return _salida(sesion, servicio.crear(sesion, usuario, entrada.programa_id, entrada.municipio_id))


@router.delete("/{solicitud_id}", status_code=204)
def descartar(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
              sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    servicio.descartar(sesion, solicitud, usuario)
    return Response(status_code=204)


@router.get("/{solicitud_id}", response_model=SolicitudSalida)
def detalle(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
            sesion: Session = Depends(obtener_sesion)):
    return _salida(sesion, servicio.exigir_propietario(sesion, solicitud_id, usuario))


@router.put("/{solicitud_id}", response_model=SolicitudSalida)
def actualizar(solicitud_id: int, entrada: FormularioSolicitud,
               usuario: Usuario = Depends(requiere_permiso(PERMISO)),
               sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    return _salida(sesion, servicio.actualizar_formulario(
        sesion, solicitud, datos_501=entrada.datos_501, datos_502=entrada.datos_502,
        aviso_privacidad=entrada.aviso_privacidad))


@router.post("/{solicitud_id}/pasos/{paso}/validar", response_model=SolicitudSalida)
def validar_paso(solicitud_id: int, paso: int, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                 sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    servicio.validar_paso(sesion, solicitud, paso)
    return _salida(sesion, solicitud)


@router.post("/{solicitud_id}/refrendo/buscar")
def buscar_refrendo(solicitud_id: int, datos: dict, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                    sesion: Session = Depends(obtener_sesion)):
    """Busca un folio de refrendo en los registros previos y devuelve sus datos para revisarlos."""
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    curp = str((solicitud.datos_502 or {}).get("curp", "")).strip().upper()
    folio = str(datos.get("folio", "")).strip()
    registro = servicio.buscar_refrendo(sesion, datos.get("anio"), folio, curp)
    if registro is None:
        raise NoEncontrado(servicio.mensaje_refrendo_inexistente(datos.get("anio"), folio))
    return {"anio": registro.anio, "folio": registro.folio, "nombre": registro.nombre,
            "programa": registro.programa_clave, "predio": registro.predio, "municipio": registro.municipio,
            "superficie_ha": str(registro.superficie_ha) if registro.superficie_ha is not None else None}


@router.get("/{solicitud_id}/resumen")
def resumen(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
            sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    resultado = []
    for paso, validar in (
        (1, lambda: servicio.validar_501(solicitud, sesion)),
        (2, lambda: servicio.validar_502(sesion, solicitud, marcar=False)),
    ):
        try:
            validar()
            errores = []
        except DatosInvalidos as error:
            errores = error.campos
        resultado.append({
            "paso": paso, "completo": not errores, "pendientes": len(errores),
            "errores": errores,
        })
    documentos = checklist(
        sesion, solicitud.id, solicitud.programa.clave,
        (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501,
    )
    for paso, grupos in ((3, {"identidad_representacion"}), (4, {"propiedad_modalidad", "programa"})):
        aplicables = [item for item in documentos
                      if item["aplica"] and item["obligatorio"] and item["grupo"] in grupos
                      and item["clave"] != "registro_502"]  # el 502 cuenta en el paso 2
        entregados = sum(item["entregado"] for item in aplicables)
        resultado.append({
            "paso": paso, "completo": entregados == len(aplicables),
            "entregados": entregados, "total": len(aplicables),
            "faltantes": [item["nombre"] for item in aplicables if not item["entregado"]],
        })
    return {"pasos": resultado, "completo": all(item["completo"] for item in resultado)}


@router.post("/{solicitud_id}/documentos", response_model=SolicitudSalida)
async def documento(solicitud_id: int, requisito: str = Form(...),
                    archivo: UploadFile = File(...),
                    usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                    sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    requerimientos.vencer(sesion, solicitud.id)  # si el plazo venció, ya no se admiten cambios
    limite = obtener_configuracion().tamano_maximo_documento_mb * 1024 * 1024
    contenido = await archivo.read(limite + 1)
    if not contenido:
        raise DatosInvalidos("El archivo está vacío.")
    servicio.agregar_documento(sesion, solicitud, requisito, archivo.filename or "documento",
                               contenido, usuario)
    return _salida(sesion, solicitud)


@router.get("/{solicitud_id}/documentos/{requisito}/archivo")
def descargar_documento(solicitud_id: int, requisito: str, ver: bool = False, descargar: bool = False,
                        usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                        sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    registro = sesion.scalar(select(DocumentoSolicitud).join(Requisito).where(
        DocumentoSolicitud.solicitud_id == solicitud.id, Requisito.clave == requisito,
    ))
    if registro is None or not registro.archivo_id:
        raise NoEncontrado("El documento no está disponible.")
    archivo = sesion.get(Archivo, registro.archivo_id)
    if ver and not descargar:  # `ver=true`: en línea, para el visor PDF (p. ej. el PTRFI en «Mi contrato»)
        return FileResponse(ruta_de_archivo(archivo), media_type=archivo.tipo_mime,
                            headers={"Content-Disposition": f'inline; filename="{archivo.nombre_original}"'})
    return FileResponse(ruta_de_archivo(archivo), media_type=archivo.tipo_mime,
                        filename=archivo.nombre_original)


@router.get("/{solicitud_id}/requisitos")
def requisitos(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
               sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    return checklist(sesion, solicitud_id, solicitud.programa.clave,
                     (solicitud.datos_501 or {}).get("tipo_persona", ""), solicitud.datos_501)


@router.delete("/{solicitud_id}/documentos/{requisito}")
def quitar_documento(solicitud_id: int, requisito: str,
                     usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                     sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    servicio.quitar_documento(sesion, solicitud, requisito, usuario)
    return _salida(sesion, solicitud)


@router.post("/{solicitud_id}/enviar", response_model=SolicitudSalida)
def enviar(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(PERMISO)),
           sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    return _salida(sesion, servicio.enviar(sesion, solicitud, usuario))


def _respuesta_acuse(sesion: Session, solicitud_id: int, tipo: str, descargar: bool):
    registro = servicio.acuse_de(sesion, solicitud_id, tipo)
    archivo = sesion.get(Archivo, registro.archivo_id)
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(archivo), media_type="application/pdf",
                        headers={"Content-Disposition": f'{disposicion}; filename="{archivo.nombre_original}"'})


@router.get("/{solicitud_id}/acuse")
def acuse(solicitud_id: int, descargar: bool = False,
          usuario: Usuario = Depends(requiere_permiso(PERMISO)),
          sesion: Session = Depends(obtener_sesion)):
    """Acuse de recepción (con folio). Se ve en el navegador; con ?descargar=true se descarga."""
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    return _respuesta_acuse(sesion, solicitud.id, "recepcion", descargar)


@router.get("/{solicitud_id}/acuse-envio")
def acuse_envio(solicitud_id: int, descargar: bool = False,
                usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                sesion: Session = Depends(obtener_sesion)):
    """Acuse de envío (con prefolio)."""
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    return _respuesta_acuse(sesion, solicitud.id, "envio", descargar)


@router.get("/{solicitud_id}/formatos/{clave}",
            summary="La solicitud llena en el formato oficial (fo-pb-501a o fo-pb-502, en PDF)")
def formato_lleno(solicitud_id: int, clave: str, formato: str = "pdf",
                  usuario: Usuario = Depends(requiere_permiso(PERMISO)),
                  sesion: Session = Depends(obtener_sesion)):
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    return formatos_llenos.formato_para_descarga(sesion, solicitud, clave, formato)


def _exigir_autollenado() -> None:
    if not obtener_configuracion().habilitar_autollenado:
        raise NoEncontrado("El autollenado no está habilitado.")


@router.post("/{solicitud_id}/autollenar/{paso}")
def autollenar(solicitud_id: int, paso: int, tipo_persona: str = "propietario",
               usuario: Usuario = Depends(requiere_permiso(PERMISO)),
               sesion: Session = Depends(obtener_sesion)):
    """SOLO PRUEBAS. Pasos 1 y 2: devuelve datos ficticios para el formulario (no los guarda; la
    persona sigue el flujo normal y las validaciones corren igual). Pasos 3 y 4: adjunta PDF de
    ejemplo por el mismo camino que una carga normal."""
    _exigir_autollenado()
    solicitud = servicio.exigir_propietario(sesion, solicitud_id, usuario)
    if solicitud.estado != "borrador":
        raise DatosInvalidos("Solo se puede autollenar un borrador.")
    if paso == 1:
        return {"datos_501": autollenado.datos_501(sesion, solicitud, tipo_persona)}
    if paso == 2:
        return {"datos_502": autollenado.datos_502(solicitud, sesion), "aviso_privacidad": True}
    return {"adjuntados": autollenado.adjuntar_documentos(sesion, solicitud, usuario, paso)}
