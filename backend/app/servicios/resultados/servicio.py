"""HU-16: publicación de resultados de una convocatoria.

Se publica una sola vez, solo con el acta del comité emitida. La foto que se guarda en `resultados_items`
nunca lleva el nombre completo, CURP, domicilio, contacto, montos ni motivos: el endpoint público lee solo
esa tabla.
"""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.excepciones import Conflicto, DatosInvalidos, NoEncontrado
from app.nucleo.tiempo import ZONA, fecha_hoy
from app.servicios.apoyos.calculo import superficie_apoyable
from app.servicios.archivos.almacenamiento import guardar_archivo
from app.servicios.archivos.pdf_documento import Columna, DocumentoPdf
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.comite import servicio as comites
from app.servicios.comite.modelos import ActaComite, AcuerdoComite
from app.servicios.priorizacion import servicio as priorizaciones
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.resultados.modelos import ResultadoItem, ResultadoPublicado
from app.servicios.solicitudes import folios
from app.servicios.solicitudes.modelos import Solicitud

LISTADOS = ("aprobados", "lista_espera", "no_procedentes")
ETIQUETA_LISTADO = {"aprobados": "Aprobados", "lista_espera": "Lista de espera", "no_procedentes": "No procedentes"}
ETIQUETA_ESTADO = {"aprobada": "Aprobada", "lista_espera": "Lista de espera", "no_procedente": "No procedente",
                   "no_aprobada": "No aprobada"}
NOTA_PRIVACIDAD = ("Los datos personales visibles al público (folio y nombre censurado) están por confirmar "
                   "con PROBOSQUE; no se publican CURP, domicilio, contacto, montos ni motivos.")


def censurar_nombre(nombre: str) -> str:
    """De cada palabra conserva la primera y la última letra; con 2 letras o menos, solo la primera.

    «María López» → `M***a L***z`.
    """
    partes = []
    for palabra in (nombre or "").split():
        partes.append(f"{palabra[0]}***" if len(palabra) <= 2 else f"{palabra[0]}***{palabra[-1]}")
    return " ".join(partes)


def _validar_listados(listados: list[str] | None) -> list[str]:
    elegidos = list(LISTADOS) if listados is None else list(dict.fromkeys(listados))
    if not elegidos:
        raise DatosInvalidos("Elige al menos un listado para publicar.",
                             [{"campo": "listados", "mensaje": "Elige al menos un listado."}])
    desconocidos = [x for x in elegidos if x not in LISTADOS]
    if desconocidos:
        raise DatosInvalidos("Listado desconocido.", [{"campo": "listados",
                                                       "mensaje": f"Listado desconocido: {desconocidos[0]}."}])
    return [x for x in LISTADOS if x in elegidos]


def obtener(sesion: Session, publicacion_id: int) -> ResultadoPublicado | None:
    return sesion.scalar(select(ResultadoPublicado).where(ResultadoPublicado.publicacion_id == publicacion_id))


def _acta_emitida(sesion: Session, publicacion_id: int) -> ActaComite | None:
    priorizacion = priorizaciones.obtener(sesion, publicacion_id)
    acta = comites.obtener_acta(sesion, priorizacion) if priorizacion else None
    return acta if acta is not None and acta.estado == "emitida" else None


def _filas(sesion: Session, publicacion: Publicacion, acta: ActaComite, listados: list[str]) -> list[dict]:
    """Filas públicas de los listados elegidos, ya con el nombre censurado."""
    programa = publicacion.programa.nombre
    acuerdos = list(sesion.scalars(select(AcuerdoComite).where(AcuerdoComite.acta_id == acta.id)))
    por_listado: dict[str, list[tuple[Solicitud, str, int | None]]] = {x: [] for x in LISTADOS}
    vistas = set()
    for acuerdo in acuerdos:
        solicitud = sesion.get(Solicitud, acuerdo.solicitud_id)
        vistas.add(solicitud.id)
        if acuerdo.decision == "aprobada":
            por_listado["aprobados"].append((solicitud, "aprobada", None))
        elif acuerdo.decision == "lista_espera":
            por_listado["lista_espera"].append((solicitud, "lista_espera", acuerdo.orden_lista_espera))
        else:
            por_listado["no_procedentes"].append((solicitud, "no_aprobada", None))
    # Las que nunca llegaron al comité: dictamen técnico o jurídico «no procede». Sin motivo.
    for solicitud in sesion.scalars(select(Solicitud).where(
            Solicitud.publicacion_id == publicacion.id, Solicitud.estado == "no_procedente").order_by(Solicitud.id)):
        if solicitud.id not in vistas and folios.folio_de(sesion, solicitud.id) is not None:
            por_listado["no_procedentes"].append((solicitud, "no_procedente", None))
    filas = []
    for listado in listados:
        elementos = por_listado[listado]
        if listado == "lista_espera":
            elementos = sorted(elementos, key=lambda e: e[2] or 0)
        else:
            elementos = sorted(elementos, key=lambda e: folios.folio_de(sesion, e[0].id).valor)
        for solicitud, estado, lugar in elementos:
            fecha = solicitud.recibida_en.astimezone(ZONA).date() if solicitud.recibida_en else None
            nombre = priorizaciones._nombre(solicitud)
            datos = solicitud.datos_501 or {}
            filas.append({"listado": listado, "folio": folios.folio_de(sesion, solicitud.id).valor,
                          "programa": programa, "nombre": censurar_nombre(nombre),
                          "fecha_solicitud": fecha, "estado": estado, "lugar_lista_espera": lugar,
                          # Solo para el PDF con el formato del listado oficial; nunca se guardan ni salen en JSON.
                          "pdf": {"nombre": nombre,
                                  "region": solicitud.region.nombre.removeprefix("Región ").replace(" ", "-", 1),
                                  "regimen": (datos.get("tipo_persona") or "—").replace("_", " "),
                                  "predio": datos.get("predio_nombre") or "—",
                                  "municipio": solicitud.municipio.nombre,
                                  "superficie": superficie_apoyable(sesion, solicitud)}})
    return filas


def _salida_filas(filas: list[dict]) -> list[dict]:
    return [{"listado": f["listado"], "folio": f["folio"], "programa": f["programa"], "nombre": f["nombre"],
             "fecha_solicitud": f["fecha_solicitud"], "estado": f["estado"],
             "estado_texto": ETIQUETA_ESTADO[f["estado"]], "lugar_lista_espera": f["lugar_lista_espera"]}
            for f in filas]


def _conteos(filas: list[dict]) -> dict:
    return {x: sum(1 for f in filas if f["listado"] == x) for x in LISTADOS}


def vista_previa(sesion: Session, publicacion_id: int, listados: list[str] | None = None) -> dict:
    """Lo que se publicaría con esos listados. No guarda nada."""
    publicacion = priorizaciones.convocatoria(sesion, publicacion_id)
    elegidos = _validar_listados(listados)
    acta = _acta_emitida(sesion, publicacion_id)
    if acta is None:
        raise Conflicto("El comité todavía no emitió el acta: no hay listados autorizados para publicar.")
    filas = _filas(sesion, publicacion, acta, elegidos)
    return {"listados": elegidos, "conteos": _conteos(filas), "items": _salida_filas(filas)}


def nombre_completo_en_pdf() -> bool:
    """Interruptor RESULTADOS_NOMBRE_COMPLETO (pedido del equipo, 2026-12-10). Encendido, el PDF lleva el nombre
    completo como el listado oficial; apagado, el nombre censurado de la tabla pública."""
    return obtener_configuracion().resultados_nombre_completo


def _pdf(publicacion: Publicacion, listados: list[str], filas: list[dict],
         firmantes: list[tuple[str, str]]) -> bytes:
    """Listados con el formato oficial de PROBOSQUE («Solicitudes aprobadas Procarbono 2017»): solo las tablas de
    solicitudes, con No., Región, Folio, Régimen, Nombre del predio, Municipio, Nombre del propietario o
    representante y Superficie (ha). Sin votos, montos ni motivos."""
    programa = f"{publicacion.programa.nombre} {publicacion.vigencia_inicio.year}"
    completo = nombre_completo_en_pdf()
    doc = DocumentoPdf(pie=f"PROBOSQUE · Resultados · {publicacion.titulo}")
    titulos = {"aprobados": ("Solicitudes aprobadas", "Superficie aprobada (ha)"),
               "lista_espera": ("Lista de espera", "Superficie (ha)"),
               "no_procedentes": ("Solicitudes no aprobadas y no procedentes", "Superficie (ha)")}

    def hectareas(valor: Decimal) -> str:
        return f"{valor.normalize():f}"

    for listado in listados:
        propias = [f for f in filas if f["listado"] == listado]
        titulo, superficie = titulos[listado]
        espera = listado == "lista_espera"
        renglones = [[str(f["lugar_lista_espera"] or "—") if espera else str(n), f["pdf"]["region"], f["folio"],
                      f["pdf"]["regimen"], f["pdf"]["predio"], f["pdf"]["municipio"],
                      f["pdf"]["nombre"] if completo else f["nombre"], hectareas(f["pdf"]["superficie"])]
                     for n, f in enumerate(propias, start=1)]
        total = None
        if listado == "aprobados" and propias:
            total = [""] * 7 + [hectareas(sum((f["pdf"]["superficie"] for f in propias), Decimal("0")))]
        doc.titulo(f"{titulo} {programa}")
        doc.tabla([Columna("Lugar" if espera else "No.", 0.55, "centro"), Columna("Región", 1.2),
                   Columna("Folio", 1.05, "centro"), Columna("Régimen", 1.05), Columna("Nombre del predio", 2.8),
                   Columna("Municipio", 1.4), Columna("Nombre del propietario o representante", 2.6),
                   Columna(superficie, 1, "centro")],
                  renglones, total=total, vacio="Sin solicitudes en este listado.")
    doc.firmas(firmantes)
    return doc.construir()


def _persona(usuario: Usuario) -> str:
    return " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno]))


def _firmantes(sesion: Session, acta) -> list[tuple[str, str]]:
    emisor = sesion.get(Usuario, acta.emitida_por_id)
    return [(_persona(emisor), "Secretaría Técnica del Comité")] if emisor else []


def pdf_vista_previa(sesion: Session, publicacion_id: int, listados: list[str] | None = None) -> bytes:
    """El PDF que se publicaría con esos listados, para revisarlo antes de publicar. No guarda nada."""
    publicacion = priorizaciones.convocatoria(sesion, publicacion_id)
    elegidos = _validar_listados(listados)
    acta = _acta_emitida(sesion, publicacion_id)
    if acta is None:
        raise Conflicto("El comité todavía no emitió el acta: no hay listados autorizados para publicar.")
    return _pdf(publicacion, elegidos, _filas(sesion, publicacion, acta, elegidos), _firmantes(sesion, acta))


def publicar(sesion: Session, publicacion_id: int, usuario: Usuario, listados: list[str] | None) -> ResultadoPublicado:
    publicacion = priorizaciones.convocatoria(sesion, publicacion_id)
    elegidos = _validar_listados(listados)
    acta = _acta_emitida(sesion, publicacion_id)
    if acta is None:
        raise Conflicto("El comité todavía no emitió el acta: no hay listados autorizados para publicar.")
    if obtener(sesion, publicacion_id) is not None:
        raise Conflicto("Los resultados de esta convocatoria ya se publicaron y no se pueden modificar.")
    filas = _filas(sesion, publicacion, acta, elegidos)
    emision = fecha_hoy()
    archivo = guardar_archivo(sesion, f"resultados-{publicacion.id}.pdf", _pdf(publicacion, elegidos, filas, [
        *_firmantes(sesion, acta), (_persona(usuario), "Publica los resultados")]))
    resultado = ResultadoPublicado(publicacion_id=publicacion_id, acta_id=acta.id, listados=elegidos,
                                   fecha_emision=emision, publicado_por_id=usuario.id,
                                   publicado_en=datetime.now(ZONA), archivo_id=archivo.id)
    sesion.add(resultado)
    sesion.flush()
    for f in filas:
        sesion.add(ResultadoItem(resultado_id=resultado.id, listado=f["listado"], folio=f["folio"],
                                 programa=f["programa"], nombre_censurado=f["nombre"],
                                 fecha_solicitud=f["fecha_solicitud"], estado=f["estado"],
                                 orden_lista_espera=f["lugar_lista_espera"]))
    sesion.flush()
    registrar(sesion, accion="resultados_publicados", recurso=f"convocatoria:{publicacion_id}",
              resultado="exitoso", detalle=",".join(elegidos), usuario_id=usuario.id)
    return resultado


def _items_publicados(sesion: Session, resultado: ResultadoPublicado) -> list[ResultadoItem]:
    return list(sesion.scalars(select(ResultadoItem).where(ResultadoItem.resultado_id == resultado.id)
                               .order_by(ResultadoItem.id)))


def _salida_publicada(sesion: Session, resultado: ResultadoPublicado) -> dict:
    publicacion = sesion.get(Publicacion, resultado.publicacion_id)
    items = [{"listado": i.listado, "folio": i.folio, "programa": i.programa, "nombre": i.nombre_censurado,
              "fecha_solicitud": i.fecha_solicitud, "estado": i.estado, "estado_texto": ETIQUETA_ESTADO[i.estado],
              "lugar_lista_espera": i.orden_lista_espera} for i in _items_publicados(sesion, resultado)]
    return {"convocatoria": {"id": publicacion.id, "titulo": publicacion.titulo,
                             "programa": publicacion.programa.nombre},
            "fecha_emision": resultado.fecha_emision, "publicado_en": resultado.publicado_en,
            "listados": resultado.listados, "conteos": _conteos(items), "items": items,
            "nota": NOTA_PRIVACIDAD}


def estado_de_convocatoria(sesion: Session, publicacion_id: int) -> dict:
    """Vista de Dirección: si se puede publicar, o qué se publicó."""
    publicacion = priorizaciones.convocatoria(sesion, publicacion_id)
    acta = _acta_emitida(sesion, publicacion_id)
    resultado = obtener(sesion, publicacion_id)
    return {"convocatoria": {"id": publicacion.id, "titulo": publicacion.titulo,
                             "programa": publicacion.programa.nombre},
            "acta_emitida": acta is not None, "numero_acuerdo": acta.numero_acuerdo if acta else "",
            "publicado": resultado is not None,
            "publicacion": _salida_publicada(sesion, resultado) if resultado else None,
            "aprobadas": sum(1 for a in sesion.scalars(select(AcuerdoComite).where(
                AcuerdoComite.acta_id == acta.id)) if a.decision == "aprobada") if acta else 0,
            "listados_disponibles": list(LISTADOS), "nota": NOTA_PRIVACIDAD}


def convocatorias_para_publicar(sesion: Session) -> list[dict]:
    """Convocatorias con acta emitida (publicadas o por publicar)."""
    filas = []
    for priorizacion in sesion.scalars(select(priorizaciones.Priorizacion).where(
            priorizaciones.Priorizacion.estado == "cerrada").order_by(priorizaciones.Priorizacion.id.desc())):
        publicacion = priorizaciones.convocatoria(sesion, priorizacion.publicacion_id)
        resultado = obtener(sesion, publicacion.id)
        acta = comites.obtener_acta(sesion, priorizacion)
        filas.append({"id": publicacion.id, "titulo": publicacion.titulo, "programa": publicacion.programa.nombre,
                      "numero_acuerdo": acta.numero_acuerdo if acta else "",
                      "publicado": resultado is not None,
                      "publicado_en": resultado.publicado_en if resultado else None})
    return filas


def archivo_id(sesion: Session, publicacion_id: int) -> int:
    resultado = obtener(sesion, publicacion_id)
    if resultado is None or not resultado.archivo_id:
        raise NoEncontrado("Los resultados de esta convocatoria no se han publicado.")
    return resultado.archivo_id


def publicados(sesion: Session) -> list[dict]:
    """Lista pública: convocatorias con resultados publicados. Lee solo `resultados_publicados`."""
    filas = []
    for resultado in sesion.scalars(select(ResultadoPublicado).order_by(ResultadoPublicado.publicado_en.desc())):
        publicacion = sesion.get(Publicacion, resultado.publicacion_id)
        filas.append({"id": publicacion.id, "titulo": publicacion.titulo, "programa": publicacion.programa.nombre,
                      "fecha_emision": resultado.fecha_emision, "listados": resultado.listados})
    return filas


def publicado(sesion: Session, publicacion_id: int) -> dict:
    resultado = obtener(sesion, publicacion_id)
    if resultado is None:
        raise NoEncontrado("Los resultados de esta convocatoria no se han publicado.")
    return _salida_publicada(sesion, resultado)
