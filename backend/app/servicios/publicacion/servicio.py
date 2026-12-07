"""Lógica de SRV-09: crear, publicar y consultar publicaciones.

Reglas del backlog:
- Una publicación se guarda como borrador o se publica (HU-03-CA-1).
- Una publicación NO se despublica. Al vencer su vigencia pasa sola a «histórica»,
  sigue publicada y ya no permite iniciar solicitudes nuevas (HU-03-CA-2).
"""
from datetime import UTC, date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo import tiempo
from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.servicios.archivos import almacenamiento
from app.servicios.bitacora import servicio as bitacora
from app.servicios.catalogo import servicio as catalogo
from app.servicios.publicacion.modelos import Publicacion, PublicacionArchivo
from app.servicios.archivos.almacenamiento import TIPOS_ARCHIVO

BORRADOR = "borrador"
PROGRAMADA = "programada"
VIGENTE = "vigente"
HISTORICA = "historica"


def estado_de(publicacion: Publicacion, hoy: date | None = None) -> str:
    """Estado calculado; no se guarda, así que cambia solo al vencer la vigencia."""
    if publicacion.publicada_en is None:
        return BORRADOR
    hoy = hoy or tiempo.fecha_hoy()
    if hoy < publicacion.vigencia_inicio:
        return PROGRAMADA
    if hoy > publicacion.vigencia_fin:
        return HISTORICA
    return VIGENTE


def _validar(titulo: str, inicio: date, fin: date) -> str:
    titulo = (titulo or "").strip()
    if not titulo:
        raise DatosInvalidos("El título es obligatorio.")
    if len(titulo) > 200:
        raise DatosInvalidos("El título no debe pasar de 200 caracteres.")
    if fin < inicio:
        raise DatosInvalidos("La vigencia termina antes de empezar.")
    return titulo


def obtener(sesion: Session, publicacion_id: int) -> Publicacion:
    publicacion = sesion.get(Publicacion, publicacion_id)
    if publicacion is None:
        raise NoEncontrado("La publicación no existe.")
    return publicacion


def _exigir_borrador(publicacion: Publicacion) -> None:
    if publicacion.publicada_en is not None:
        raise Conflicto("La publicación ya está publicada y no se puede modificar ni despublicar.")


def _exigir_sin_traslape(sesion: Session, publicacion: Publicacion) -> None:
    """Solo puede haber UNA convocatoria activa por programa: la vigencia de una publicación
    nueva no puede traslaparse con la de otra ya publicada del mismo programa."""
    for otra in publicadas_de_programa(sesion, publicacion.programa_id):
        if otra.id == publicacion.id:
            continue
        if otra.vigencia_inicio <= publicacion.vigencia_fin and otra.vigencia_fin >= publicacion.vigencia_inicio:
            raise Conflicto(
                f"El programa ya tiene publicada la convocatoria «{otra.titulo}» con vigencia del "
                f"{otra.vigencia_inicio.strftime('%d/%m/%Y')} al {otra.vigencia_fin.strftime('%d/%m/%Y')}. "
                "Solo puede haber una convocatoria activa por programa: ajusta la vigencia para que "
                "no se traslape.")


def _publicar(sesion: Session, publicacion: Publicacion, usuario_id: int) -> None:
    if not any(relacion.tipo == "convocatoria" for relacion in publicacion.archivos):
        raise DatosInvalidos("Para publicar hay que adjuntar al menos un archivo de tipo convocatoria.")
    _exigir_sin_traslape(sesion, publicacion)
    publicacion.publicada_en = datetime.now(UTC)
    publicacion.publicada_por_id = usuario_id
    bitacora.registrar(sesion, accion="publicar", recurso=f"publicacion/{publicacion.id}",
                       resultado="exitoso", usuario_id=usuario_id,
                       detalle=f"programa={publicacion.programa.clave}")


def _validar_priorizacion(presupuesto_total, cupos_maximos, tarifa_por_ha) -> None:
    errores = []
    for campo, valor in (("presupuesto_total", presupuesto_total), ("cupos_maximos", cupos_maximos),
                         ("tarifa_por_ha", tarifa_por_ha)):
        if valor is not None and valor < 0:
            errores.append({"campo": campo, "mensaje": "No puede ser negativo."})
    if errores:
        raise DatosInvalidos("Los datos de priorización no son válidos.", errores)


def crear(sesion: Session, *, usuario_id: int, programa_clave: str, titulo: str,
          vigencia_inicio: date, vigencia_fin: date, nombre_pdf: str | None,
          contenido_pdf: bytes | None, publicar: bool, presupuesto_total=None,
          cupos_maximos: int | None = None, tarifa_por_ha=None) -> Publicacion:
    titulo = _validar(titulo, vigencia_inicio, vigencia_fin)
    _validar_priorizacion(presupuesto_total, cupos_maximos, tarifa_por_ha)
    programa = catalogo.programa_por_clave(sesion, programa_clave)
    publicacion = Publicacion(programa_id=programa.id, titulo=titulo, vigencia_inicio=vigencia_inicio,
                              vigencia_fin=vigencia_fin, creada_por_id=usuario_id,
                              presupuesto_total=presupuesto_total, cupos_maximos=cupos_maximos,
                              tarifa_por_ha=tarifa_por_ha)
    sesion.add(publicacion)
    sesion.flush()
    sesion.refresh(publicacion)
    if contenido_pdf:
        agregar_archivo(sesion, publicacion, usuario_id=usuario_id,
                        nombre_original=nombre_pdf or "convocatoria.pdf",
                        contenido=contenido_pdf, tipo="convocatoria", etiqueta="Convocatoria")
    if publicar:
        _publicar(sesion, publicacion, usuario_id)
    return publicacion


def actualizar_borrador(sesion: Session, publicacion_id: int, *, usuario_id: int, programa_clave: str,
                        titulo: str, vigencia_inicio: date, vigencia_fin: date,
                        nombre_pdf: str | None, contenido_pdf: bytes | None,
                        publicar: bool, presupuesto_total=None, cupos_maximos: int | None = None,
                        tarifa_por_ha=None) -> Publicacion:
    publicacion = obtener(sesion, publicacion_id)
    _exigir_borrador(publicacion)
    _validar_priorizacion(presupuesto_total, cupos_maximos, tarifa_por_ha)
    publicacion.presupuesto_total, publicacion.cupos_maximos = presupuesto_total, cupos_maximos
    publicacion.tarifa_por_ha = tarifa_por_ha
    publicacion.titulo = _validar(titulo, vigencia_inicio, vigencia_fin)
    publicacion.programa_id = catalogo.programa_por_clave(sesion, programa_clave).id
    publicacion.vigencia_inicio, publicacion.vigencia_fin = vigencia_inicio, vigencia_fin
    if contenido_pdf:
        agregar_archivo(sesion, publicacion, usuario_id=usuario_id,
                        nombre_original=nombre_pdf or "convocatoria.pdf",
                        contenido=contenido_pdf, tipo="convocatoria", etiqueta="Convocatoria")
    sesion.flush()
    sesion.refresh(publicacion)
    if publicar:
        _publicar(sesion, publicacion, usuario_id)
    return publicacion


def publicar_borrador(sesion: Session, publicacion_id: int, usuario_id: int) -> Publicacion:
    publicacion = obtener(sesion, publicacion_id)
    _exigir_borrador(publicacion)
    _publicar(sesion, publicacion, usuario_id)
    return publicacion


def eliminar_borrador(sesion: Session, publicacion_id: int) -> None:
    publicacion = obtener(sesion, publicacion_id)
    _exigir_borrador(publicacion)
    sesion.delete(publicacion)


def _validar_tipo_etiqueta(tipo: str, etiqueta: str) -> str:
    if tipo not in TIPOS_ARCHIVO:
        raise DatosInvalidos("El tipo de archivo no es válido.")
    etiqueta = etiqueta.strip()
    if tipo == "otro" and not etiqueta:
        raise DatosInvalidos("La etiqueta es obligatoria para el tipo otro.")
    if not etiqueta:
        etiqueta = TIPOS_ARCHIVO[tipo]
    if len(etiqueta) > 200:
        raise DatosInvalidos("La etiqueta no debe pasar de 200 caracteres.")
    return etiqueta


def agregar_archivo(
    sesion: Session, publicacion: Publicacion, *, usuario_id: int,
    nombre_original: str, contenido: bytes, tipo: str, etiqueta: str,
) -> PublicacionArchivo:
    _exigir_borrador(publicacion)
    etiqueta = _validar_tipo_etiqueta(tipo, etiqueta)
    archivo = almacenamiento.guardar_archivo(sesion, nombre_original, contenido)
    relacion = PublicacionArchivo(
        publicacion_id=publicacion.id,
        archivo_id=archivo.id,
        tipo=tipo,
        etiqueta=etiqueta,
        orden=len(publicacion.archivos),
    )
    sesion.add(relacion)
    sesion.flush()
    sesion.refresh(publicacion)
    bitacora.registrar(
        sesion, accion="agregar_archivo", recurso=f"publicacion/{publicacion.id}",
        resultado="exitoso", usuario_id=usuario_id,
        detalle=f"archivo={archivo.id};tipo={tipo};etiqueta={etiqueta}",
    )
    return relacion


def obtener_relacion(publicacion: Publicacion, archivo_id: int) -> PublicacionArchivo:
    relacion = next((r for r in publicacion.archivos if r.archivo_id == archivo_id), None)
    if relacion is None:
        raise NoEncontrado("El archivo no pertenece a la publicación.")
    return relacion


def quitar_archivo(sesion: Session, publicacion_id: int, archivo_id: int, usuario_id: int) -> None:
    publicacion = obtener(sesion, publicacion_id)
    _exigir_borrador(publicacion)
    relacion = obtener_relacion(publicacion, archivo_id)
    sesion.delete(relacion)
    sesion.flush()
    bitacora.registrar(
        sesion, accion="quitar_archivo", recurso=f"publicacion/{publicacion_id}",
        resultado="exitoso", usuario_id=usuario_id,
        detalle=f"archivo={archivo_id}",
    )


def actualizar_archivo(
    sesion: Session, publicacion_id: int, archivo_id: int, *,
    usuario_id: int, tipo: str, etiqueta: str,
) -> PublicacionArchivo:
    publicacion = obtener(sesion, publicacion_id)
    _exigir_borrador(publicacion)
    relacion = obtener_relacion(publicacion, archivo_id)
    relacion.tipo = tipo
    relacion.etiqueta = _validar_tipo_etiqueta(tipo, etiqueta)
    sesion.flush()
    bitacora.registrar(
        sesion, accion="editar_archivo", recurso=f"publicacion/{publicacion_id}",
        resultado="exitoso", usuario_id=usuario_id,
        detalle=f"archivo={archivo_id};tipo={tipo};etiqueta={relacion.etiqueta}",
    )
    return relacion


def listar(sesion: Session, programa_clave: str | None = None) -> list[Publicacion]:
    consulta = select(Publicacion).order_by(Publicacion.vigencia_inicio.desc(), Publicacion.id.desc())
    if programa_clave:
        consulta = consulta.where(Publicacion.programa.has(clave=programa_clave))
    return list(sesion.scalars(consulta))


# ---------------- Consulta pública (HU-02) ----------------

def publicadas_de_programa(sesion: Session, programa_id: int) -> list[Publicacion]:
    return list(sesion.scalars(
        select(Publicacion)
        .where(Publicacion.programa_id == programa_id, Publicacion.publicada_en.is_not(None))
        .order_by(Publicacion.vigencia_inicio.desc(), Publicacion.id.desc())))


def resumen_de_programa(sesion: Session, programa_id: int) -> dict:
    """Qué muestra el portal para un programa (HU-02-CA-1 y HU-02-CA-2)."""
    publicadas = publicadas_de_programa(sesion, programa_id)
    vigentes = [p for p in publicadas if estado_de(p) == VIGENTE]
    ultima = max(publicadas, key=lambda p: p.publicada_en, default=None)
    if vigentes:
        estado, principal = VIGENTE, vigentes[0]
    elif any(estado_de(p) == HISTORICA for p in publicadas):
        estado = HISTORICA
        principal = next(p for p in publicadas if estado_de(p) == HISTORICA)
    else:
        estado, principal = "sin_convocatoria", None
    return {"estado": estado, "convocatoria_abierta": estado == VIGENTE,
            "publicacion": principal, "ultima_publicada": ultima}


def publicacion_publica(sesion: Session, publicacion_id: int) -> Publicacion:
    """Solo se exponen al público las publicaciones ya publicadas."""
    publicacion = sesion.get(Publicacion, publicacion_id)
    if publicacion is None or publicacion.publicada_en is None:
        raise NoEncontrado("La publicación no existe.")
    return publicacion


def convocatoria_vigente(sesion: Session, programa_id: int) -> Publicacion | None:
    """La convocatoria vigente del programa, si la hay (única por regla de publicación)."""
    return next((p for p in publicadas_de_programa(sesion, programa_id) if estado_de(p) == VIGENTE), None)
