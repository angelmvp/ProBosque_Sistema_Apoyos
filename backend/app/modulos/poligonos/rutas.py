"""HU-10: polígono georreferenciado del predio. HU-10.5: validación de la Delegación Regional."""
from fastapi import APIRouter, Depends, File, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.base_datos import obtener_sesion
from app.nucleo.excepciones import AccesoDenegado, DatosInvalidos, NoEncontrado
from app.servicios.archivos.almacenamiento import ruta_de_archivo
from app.servicios.archivos.modelos import Archivo
from app.servicios.autenticacion.dependencias import requiere_permiso
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.autenticacion.servicio import permisos_de
from app.servicios.expedientes.modelos import Expediente
from app.servicios.requisitos.servicio import checklist
from app.servicios.seguimiento import dictamenes, poligonos
from app.servicios.seguimiento import zona as zonas
from app.servicios.solicitudes import servicio as solicitudes
from app.servicios.solicitudes.modelos import Solicitud

router = APIRouter(prefix="/api/poligonos", tags=["Polígonos"])
CAPTURAR, VER, VALIDAR = "poligonos.capturar", "poligonos.ver", "poligonos.validar"
# HU-10.5: identificación y documentos del predio que la Delegación consulta al validar el polígono.
DOCUMENTOS_VALIDACION = ("identificacion", "propiedad", "acta_incorporacion", "registro_plantacion",
                         "proyecto_rhf", "certificado_manejo")


class Vertice(BaseModel):
    lat: float
    lon: float


class PoligonoEntrada(BaseModel):
    vertices: list[Vertice]


class ValidacionEntrada(BaseModel):
    decision: str  # validar | devolver
    zona_correcta: bool = False
    trazo_correcto: bool = False
    observaciones: str = Field(default="", max_length=3000)


def _nombre(sesion: Session, usuario_id: int | None) -> str:
    usuario = sesion.get(Usuario, usuario_id) if usuario_id else None
    if usuario is None:
        return ""
    return " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))


def _poligono_dict(sesion: Session, poligono) -> dict:
    datos = poligonos.a_dict(poligono)
    datos["capturado_por"] = _nombre(sesion, poligono.capturado_por_id)
    datos["validacion"]["validado_por"] = _nombre(sesion, poligono.validado_por_id)
    return datos


def _solicitud(sesion: Session, solicitud_id: int, usuario: Usuario) -> Solicitud:
    solicitud = sesion.get(Solicitud, solicitud_id)
    if solicitud is None:
        raise NoEncontrado("La solicitud no existe.")
    if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
        raise AccesoDenegado("La solicitud no pertenece a tu delegación.")
    return solicitud


def _documentos(sesion: Session, solicitud: Solicitud) -> list[dict]:
    datos = solicitud.datos_501 or {}
    return [d for d in checklist(sesion, solicitud.id, solicitud.programa.clave, datos.get("tipo_persona", ""), datos)
            if d["clave"] in DOCUMENTOS_VALIDACION and (d["aplica"] or d["archivo_id"])]


def _datos_para_validar(sesion: Session, solicitud: Solicitud) -> dict:
    """Lo registrado en la solicitud, sus documentos y el expediente, para quien valida el polígono."""
    s501, s502 = solicitud.datos_501 or {}, solicitud.datos_502 or {}
    unir = lambda *claves: " ".join(str(s502[c]) for c in claves if s502.get(c))  # noqa: E731
    numero = " ".join(filter(None, [s502.get("numero_exterior") and f"núm. {s502['numero_exterior']}",
                                    s502.get("numero_interior") and f"int. {s502['numero_interior']}"]))
    domicilio = ", ".join(filter(None, [
        unir("calle"), numero, s502.get("colonia"), s502.get("localidad"), s502.get("municipio"),
        s502.get("entidad"), s502.get("codigo_postal") and f"C.P. {s502['codigo_postal']}"]))
    expediente = sesion.scalar(select(Expediente).where(Expediente.solicitud_id == solicitud.id))
    return {
        "expediente_id": expediente.id if expediente else None,
        "registro": {
            "solicitante": unir("nombres", "primer_apellido", "segundo_apellido"),
            "curp": s502.get("curp", ""),
            "identificacion": " · ".join(filter(None, [s502.get("tipo_identificacion"),
                                                       s502.get("folio_identificacion")])),
            "telefono": s502.get("telefono_celular") or s502.get("telefono_fijo", ""),
            "correo": s502.get("correo_electronico", ""),
            "domicilio": domicilio,
            "predio": s501.get("predio_nombre", ""),
            "ubicacion_predio": ", ".join(filter(None, [
                s501.get("poblacion_localidad"), solicitud.municipio.nombre,
                s501.get("predio_codigo_postal") and f"C.P. {s501['predio_codigo_postal']}"])),
        },
        "documentos": [{"clave": d["clave"], "numero": d["numero"], "nombre": d["nombre"],
                        "archivo_nombre": d["archivo_nombre"],
                        "url_archivo": (f"/api/poligonos/solicitudes/{solicitud.id}/documentos/{d['clave']}/archivo"
                                        if d["archivo_id"] else None)}
                       for d in _documentos(sesion, solicitud)],
    }


@router.get("/pendientes", summary="Solicitudes con folio para capturar polígono")
def pendientes(usuario: Usuario = Depends(requiere_permiso(VER)), sesion: Session = Depends(obtener_sesion)):
    filas = []
    for solicitud in dictamenes.elegibles_para_dictamen(sesion):
        if usuario.region_id is not None and solicitud.region_id != usuario.region_id:
            continue
        poligono = poligonos.obtener(sesion, solicitud.id)
        filas.append({"solicitud_id": solicitud.id, "folio": solicitudes.folio_de(sesion, solicitud.id).valor,
                      "programa": solicitud.programa.nombre, "municipio": solicitud.municipio.nombre,
                      "superficie_declarada_ha": poligonos._declarada_ha(solicitud),
                      "poligono": None if poligono is None else {
                          "superficie_calculada_ha": poligono.superficie_calculada_ha,
                          "elegible": poligono.elegible,
                          # HU-10.5: None si la validación de la Delegación está desactivada.
                          "validacion": poligono.validacion if poligonos.validacion_activa() else None}})
    return filas


@router.post("/coordenadas", summary="Lee un archivo de coordenadas (lat,lon por renglón)")
async def leer_coordenadas(archivo: UploadFile = File(...), _=Depends(requiere_permiso(CAPTURAR))):
    contenido = await archivo.read()
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise DatosInvalidos("El archivo debe ser texto (CSV o TXT) en UTF-8.")
    return {"vertices": poligonos.parsear_coordenadas(texto)}


@router.get("/solicitudes/{solicitud_id}")
def obtener(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
            sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    poligono = poligonos.obtener(sesion, solicitud.id)
    dictamen = dictamenes.obtener(sesion, solicitud.id)
    # Los datos personales y documentos solo viajan a quien valida.
    extra = _datos_para_validar(sesion, solicitud) if VALIDAR in permisos_de(usuario) else {}
    return {**extra, "solicitud_id": solicitud.id, "folio": solicitudes.folio_de(sesion, solicitud.id).valor
            if solicitudes.folio_de(sesion, solicitud.id) else None,
            "programa": solicitud.programa.nombre,
            # Ubicación declarada en la solicitud: centra el mapa del predio (HU-10).
            "municipio": solicitud.municipio.nombre,
            "localidad": (solicitud.datos_501 or {}).get("poblacion_localidad", ""),
            "predio": (solicitud.datos_501 or {}).get("predio_nombre", ""),
            "validar_zona": zonas.validar_zona_activa(),
            "validacion_activa": poligonos.validacion_activa(),
            "puntos_validacion": poligonos.PUNTOS_VALIDACION,
            "estado_solicitud": solicitud.estado,
            "dictamen_emitido": bool(dictamen and dictamen.estado == "emitido"),
            "superficie_declarada_ha": poligonos._declarada_ha(solicitud),
            "minimo_programa_ha": poligonos.MINIMOS_HA.get(solicitud.programa.clave),
            "poligono": _poligono_dict(sesion, poligono) if poligono else None}


@router.get("/solicitudes/{solicitud_id}/zona", summary="Municipio y zona cercana de la solicitud, para el mapa")
def zona(solicitud_id: int, usuario: Usuario = Depends(requiere_permiso(VER)),
         sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    datos = solicitud.datos_501 or {}
    return zonas.zonas_de(solicitud.municipio.nombre, datos.get("poblacion_localidad", ""),
                          datos.get("predio_codigo_postal", ""))


@router.get("/solicitudes/{solicitud_id}/documentos/{clave}/archivo",
            summary="HU-10.5: identificación o documento del predio, para validar el polígono")
def documento(solicitud_id: int, clave: str, descargar: bool = False,
              usuario: Usuario = Depends(requiere_permiso(VALIDAR)), sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    encontrado = next((d for d in _documentos(sesion, solicitud) if d["clave"] == clave and d["archivo_id"]), None)
    if encontrado is None:
        raise NoEncontrado("El documento no está disponible.")
    registro = sesion.get(Archivo, encontrado["archivo_id"])
    disposicion = "attachment" if descargar else "inline"
    return FileResponse(ruta_de_archivo(registro), media_type=registro.tipo_mime,
                        headers={"Content-Disposition": f'{disposicion}; filename="{registro.nombre_original}"'})


@router.put("/solicitudes/{solicitud_id}", summary="Guarda el polígono y valida el predio")
def guardar(solicitud_id: int, entrada: PoligonoEntrada,
            usuario: Usuario = Depends(requiere_permiso(CAPTURAR)),
            sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    poligono = poligonos.registrar_poligono(sesion, solicitud, usuario,
                                            [v.model_dump() for v in entrada.vertices])
    return _poligono_dict(sesion, poligono)


@router.post("/solicitudes/{solicitud_id}/validacion",
             summary="HU-10.5: la Delegación valida el polígono o lo devuelve al técnico de campo")
def validar(solicitud_id: int, entrada: ValidacionEntrada,
            usuario: Usuario = Depends(requiere_permiso(VALIDAR)),
            sesion: Session = Depends(obtener_sesion)):
    solicitud = _solicitud(sesion, solicitud_id, usuario)
    poligono = poligonos.validar_poligono(sesion, solicitud, usuario, entrada.decision, entrada.zona_correcta,
                                          entrada.trazo_correcto, entrada.observaciones)
    return _poligono_dict(sesion, poligono)
