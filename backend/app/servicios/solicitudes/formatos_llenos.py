"""La Solicitud Única (FO-PB-501-A) y el Registro de Información (FO-PB-502) llenos.

Se toman las plantillas oficiales de `docs/formatos/` (las mismas que se descargan en blanco en
HU-02) y se escriben en ellas los datos capturados en el asistente. El resultado es un .docx con
el mismo diseño del formato. Las celdas se ubican por su posición en las tablas de la plantilla:
si el área cambia el formato, hay que revisar este archivo.
"""
import re
from datetime import datetime
from functools import lru_cache
from io import BytesIO
from zoneinfo import ZoneInfo

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from docx.text.paragraph import Paragraph
from fastapi import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.configuracion import obtener_configuracion
from app.nucleo.excepciones import NoEncontrado
from app.servicios import programas
from app.servicios.archivos import firmas
from app.servicios.solicitudes import conversion
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.catalogo.formatos import FORMATOS, ruta_formato
from app.servicios.requisitos.servicio import checklist
from app.servicios.solicitudes.modelos import Recepcion, Solicitud

ZONA = ZoneInfo("America/Mexico_City")
CLAVES = ("fo-pb-501a", "fo-pb-502")
MARCA = "  X  "
TAMANO = Pt(9)

# Grupo del sistema -> texto que lo identifica en el formato (I.4).
GRUPOS_EN_FORMATO = {
    "Mujeres": "Grupos de mujeres",
    "Pueblos y comunidades indígenas": "Grupos de mujeres",
    "Personas que se autoreconocen como afromexicanas": "afromexicanas",
    "Personas con enfermedades crónico degenerativas": "enfermedades",
    "Víctimas u ofendidas en delitos con perspectiva de género": "Víctimas",
    "Personas repatriadas": "Repatriadas",
    "Mujeres cuidadoras de hijas e hijos menores de mujeres privadas de la libertad": "Mujeres cuidadoras",
    "Ninguno": "Ninguno",
}
TIPOS_PERSONA = ("propietario", "poseedor", "nucleo_agrario", "sociedad")


# ---------- utilidades sobre el documento ----------
def _celda(tabla, fila: int, columna: int):
    return tabla.rows[fila].cells[columna]


def _escribir(celda, texto) -> None:
    """Escribe en una celda vacía de la plantilla."""
    texto = "" if texto is None else str(texto).strip()
    if not texto:
        return
    corrida = celda.paragraphs[0].add_run(texto)
    corrida.font.size = TAMANO


def _texto(parrafo) -> str:
    return "".join(t.text or "" for t in parrafo.iter(qn("w:t")))


def _parrafos(celda) -> list:
    return list(celda._tc.iter(qn("w:p")))


def _parrafo(celda, contiene: str):
    return next((p for p in _parrafos(celda) if contiene in _texto(p)), None)


def _sustituir(parrafo, patron: str, valores: list) -> None:
    """Reemplaza la n-ésima coincidencia de `patron` por valores[n] (None la deja igual),
    aunque el texto esté repartido en varias corridas de Word."""
    if parrafo is None:
        return
    nodos = list(parrafo.iter(qn("w:t")))
    textos = [t.text or "" for t in nodos]
    coincidencias = list(re.finditer(patron, "".join(textos)))
    for n in reversed(range(len(coincidencias))):
        nuevo = valores[n] if n < len(valores) else None
        if nuevo is None:
            continue
        inicio, fin = coincidencias[n].span()
        posicion, primero = 0, True
        for i, texto in enumerate(textos):
            a, b = posicion, posicion + len(texto)
            posicion = b
            if b <= inicio or a >= fin:
                continue
            desde, hasta = max(inicio, a) - a, min(fin, b) - a
            textos[i] = texto[:desde] + (nuevo if primero else "") + texto[hasta:]
            primero = False
    for nodo, texto in zip(nodos, textos):
        if nodo.text != texto:
            nodo.text = texto
            nodo.set(qn("xml:space"), "preserve")


def _guiones(parrafo, valores: list) -> None:
    """Escribe los valores sobre las líneas «_____» del formato (vacío: deja la línea)."""
    _sustituir(parrafo, r"_{2,}", [f" {v} " if _hay(v) else None for v in valores])


def _marcar(parrafo, indice: int = 0) -> None:
    """Marca con X el paréntesis número `indice` del párrafo: «Si (   )»."""
    valores = [None] * (indice + 1)
    valores[indice] = f"({MARCA})"
    _sustituir(parrafo, r"\(\s*\)", valores)


def _agregar(parrafo, texto: str) -> None:
    if parrafo is None:
        return
    corrida = Paragraph(parrafo, None).add_run(texto)
    corrida.bold = True


def _hay(valor) -> bool:
    return valor is not None and str(valor).strip() not in ("", "0", "0.0")


def _fecha(valor) -> str:
    if not valor:
        return ""
    if isinstance(valor, str):
        try:
            valor = datetime.fromisoformat(valor)
        except ValueError:
            return valor
    if isinstance(valor, datetime) and valor.tzinfo:
        valor = valor.astimezone(ZONA)
    return valor.strftime("%d/%m/%Y")


def _firmar(celda, nombre: str, antes_de=None, rotulo: str = "") -> None:
    """Pone la firma de muestra y el nombre de quien interviene, antes del párrafo indicado."""
    if not nombre:
        return
    destino = antes_de if antes_de is not None else celda.paragraphs[0]
    firma = destino.insert_paragraph_before("")
    firma.alignment = 1  # centrado
    ancho, alto = firmas.medidas(nombre, 130, 24)
    firma.add_run().add_picture(firmas.png(nombre), width=Pt(ancho), height=Pt(alto))
    pie = destino.insert_paragraph_before("")
    pie.alignment = 1
    pie.add_run(" · ".join(filter(None, [nombre, rotulo, firmas.ROTULO]))).font.size = Pt(7)


def _no_aplica(celda, texto: str = "No aplica") -> None:
    parrafo = celda.paragraphs[0].insert_paragraph_before("")
    parrafo.alignment = 1
    parrafo.add_run(texto).font.size = Pt(8)


def _compactar(documento) -> None:
    """Ajustes para que el PDF conserve las hojas del formato: LibreOffice da alto a los renglones vacíos
    del encabezado (Word casi no) y la sección final vacía de las plantillas sale como hoja en blanco."""
    for seccion in documento.sections:
        parrafos = list(seccion.header._element.iterchildren(qn("w:p")))
        for parrafo in parrafos[:-1]:
            if not _texto(parrafo).strip() and not any(
                    True for _ in parrafo.iter(qn("w:drawing"), qn("w:pict"), qn("w:sectPr"))):
                seccion.header._element.remove(parrafo)
    cuerpo = documento.element.body
    final = cuerpo.find(qn("w:sectPr"))
    hijos = [h for h in cuerpo.iterchildren() if h is not final]
    for posicion in reversed(range(len(hijos))):
        propia = hijos[posicion].find(f"{qn('w:pPr')}/{qn('w:sectPr')}")
        if propia is None:
            continue
        sobrantes = hijos[posicion + 1:]
        if all(not _texto(h).strip() for h in sobrantes):
            for sobrante in sobrantes:
                cuerpo.remove(sobrante)
            propia.getparent().remove(propia)
            cuerpo.replace(final, propia)
        break


def _paginar_501(documento) -> None:
    """La hoja 2 empieza en el comprobante, como marca el formato, y cabe completa."""
    documento.sections[0].top_margin = Cm(2.3)  # el encabezado no debe pisar la tabla
    anterior_vacio = False
    for bloque in list(documento.element.body.iterchildren(qn("w:p"), qn("w:tbl"))):
        vacio = bloque.tag == qn("w:p") and not _texto(bloque).strip() and not any(
            True for _ in bloque.iter(qn("w:drawing"), qn("w:pict"), qn("w:br"), qn("w:sectPr")))
        if vacio and anterior_vacio:
            documento.element.body.remove(bloque)
        anterior_vacio = vacio
    for parrafo in documento.paragraphs:
        if parrafo.text.lstrip().startswith("Comprobante de recepción"):
            parrafo.paragraph_format.page_break_before = True
            break


def _nombre_cuenta(usuario) -> str:
    return " ".join(filter(None, [usuario.nombre, usuario.apellido_paterno, usuario.apellido_materno])) \
        if usuario else ""


def _persona_501(datos: dict, clave: str) -> str:
    persona = (datos.get("personas") or {}).get(clave) or {}
    return " ".join(filter(None, [persona.get(c) for c in ("nombre", "primer_apellido", "segundo_apellido")]))


def _firmas_501(sesion: Session, solicitud: Solicitud, tablas, con_recepcion: bool) -> None:
    """Firman las personas capturadas al enviar; la Delegación, solo cuando ya recibió la solicitud."""
    if not solicitud.enviada_en:
        return
    datos = solicitud.datos_501 or {}
    colectiva = datos.get("tipo_persona") in ("nucleo_agrario", "sociedad", "otro")
    firmantes = [("solicitante", "Persona solicitante")] + (
        [("secretario", "Secretaría"), ("tesorero", "Tesorería")] if colectiva
        else [("segunda_beneficiaria", "Segunda beneficiaria")])
    for posicion, columna in enumerate((0, 2, 4)):
        celda = _celda(tablas[7], 0, columna)
        clave, cargo = firmantes[posicion] if posicion < len(firmantes) else ("", "")
        nombre = _persona_501(datos, clave) if clave else ""
        if nombre:
            _firmar(celda, nombre, rotulo=cargo)
        else:
            _no_aplica(celda)
    if datos.get("tipo_persona") != "nucleo_agrario":
        _no_aplica(_celda(tablas[8], 0, 0))
    recepcion = sesion.scalar(select(Recepcion).where(Recepcion.solicitud_id == solicitud.id))
    if recepcion is None or not con_recepcion:
        return
    receptor = _nombre_cuenta(sesion.get(Usuario, recepcion.receptor_id))
    celda = _celda(tablas[5], 0, 2)
    linea = next((p for p in celda.paragraphs if "____" in p.text), celda.paragraphs[-1])
    _firmar(celda, receptor, antes_de=linea)
    celda = _celda(tablas[8], 1, 2)
    _firmar(celda, receptor, rotulo="Delegación Regional Forestal")
    _no_aplica(_celda(tablas[8], 0, 4), "Sello de muestra")


def _guardar(documento) -> bytes:
    _compactar(documento)
    salida = BytesIO()
    documento.save(salida)
    return salida.getvalue()


def _folios_refrendo(datos_501: dict) -> str:
    refrendo = datos_501.get("refrendo") or {}
    if refrendo.get("aplica") != "si":
        return ""
    return "; ".join(f"{fila.get('anio')}: {fila.get('folio')}"
                     for fila in refrendo.get("folios") or [] if fila.get("folio"))


# ---------- FO-PB-501-A ----------
def _llenar_501(sesion: Session, solicitud: Solicitud, folio: str, con_recepcion: bool = True) -> bytes:
    """Sin `con_recepcion` sale como la envió la persona: sin folio, fecha de recepción ni firma de la Delegación."""
    documento = Document(str(ruta_formato("fo-pb-501a")))
    tablas = documento.tables
    datos = solicitud.datos_501 or {}
    sup = datos.get("superficies") or {}

    # Encabezado: los valores van en los recuadros de arriba de cada rótulo.
    _escribir(_celda(tablas[0], 0, 0), _fecha(solicitud.recibida_en) if con_recepcion else "")
    _escribir(_celda(tablas[0], 0, 2), folio)
    _escribir(_celda(tablas[0], 0, 4), _folios_refrendo(datos))

    # I. Datos generales de la persona solicitante
    t = tablas[1]
    tipo = datos.get("tipo_persona", "")
    for columna, clave in zip((2, 4, 5, 7), TIPOS_PERSONA):
        if tipo == clave:
            _marcar(_parrafos(_celda(t, 1, columna))[0])
    if tipo == "otro":
        _agregar(_parrafo(_celda(t, 2, 2), "Otro"), f" {datos.get('tipo_persona_otro', '')}")
    _escribir(_celda(t, 3, 2), datos.get("denominacion"))
    personas = datos.get("personas") or {}
    for fila, clave in zip((5, 6, 7, 8), ("solicitante", "secretario", "tesorero", "segunda_beneficiaria")):
        persona = personas.get(clave) or {}
        _escribir(_celda(t, fila, 1), persona.get("nombre"))
        _escribir(_celda(t, fila, 3), persona.get("primer_apellido"))
        _escribir(_celda(t, fila, 6), persona.get("segundo_apellido"))
    marcados = set()
    for grupo in datos.get("grupos") or []:
        texto = GRUPOS_EN_FORMATO.get(grupo)
        if not texto or texto in marcados:
            continue
        marcados.add(texto)
        for columna in (2, 5):
            parrafo = _parrafo(_celda(t, 9, columna), texto)
            if parrafo is not None:
                _agregar(parrafo, f" ({MARCA})")
                break

    # II. Datos generales del predio
    t = tablas[2]
    _escribir(_celda(t, 2, 0), datos.get("predio_nombre"))
    _escribir(_celda(t, 4, 0), solicitud.municipio.nombre)
    _escribir(_celda(t, 4, 1), datos.get("poblacion_localidad"))
    if datos.get("pmf_vigente") in ("si", "no"):
        _marcar(_parrafo(_celda(t, 4, 2), "Si"), 0 if datos["pmf_vigente"] == "si" else 1)
    if datos.get("cuenta_certificado") in ("si", "no"):
        _marcar(_parrafo(_celda(t, 4, 3), "Si"), 0 if datos["cuenta_certificado"] == "si" else 1)
    _guiones(_parrafo(_celda(t, 4, 3), "Tipo"), [datos.get("tipo_certificado")])

    # III. Programa a solicitar: solo el renglón del programa elegido.
    t = tablas[3]
    total = datos.get("superficie_total")
    programa = solicitud.programa.clave
    if programa == "restauracion_hidrologico_forestal":
        _guiones(_parrafo(_celda(t, 2, 1), "Superficie"), [total])
        celda = _celda(t, 3, 0)
        _guiones(_parrafo(celda, "Modalidad uno"), [sup.get("rhf_modalidad_uno"), sup.get("rhf_modalidad_dos")])
        _guiones(_parrafo(celda, "Bosques de Agua"), [sup.get("rhf_bosques_agua")])
        _guiones(_parrafo(celda, "Preservación"), [sup.get("rhf_preservacion_2023"),
                                                   sup.get("rhf_preservacion_2024"),
                                                   sup.get("rhf_preservacion_2025")])
    elif programa == "plantaciones_sustentables":
        _guiones(_parrafo(_celda(t, 4, 1), "Superficie"), [total])
        celda = _celda(t, 5, 0)
        plantacion = ("ps_maderable", "ps_navidena", "ps_agave", "ps_celulosico", "ps_dendroenergeticos",
                      "ps_follaje", "ps_biocombustible", "ps_agroforestal", "ps_otros")
        suma = sum(float(sup.get(c) or 0) for c in plantacion)
        _guiones(_parrafo(celda, "1. Plantación"), [f"{suma:g}" if suma else None])
        _guiones(_parrafo(celda, "Maderable:"), [sup.get(c) for c in plantacion[:5]])
        _guiones(_parrafo(celda, "Follaje"), [sup.get(c) for c in plantacion[5:]])
        _guiones(_parrafo(celda, "Superficie:  2023"), [sup.get("ps_mantenimiento_2023"),
                                                        sup.get("ps_mantenimiento_2024"),
                                                        sup.get("ps_mantenimiento_2025")])
        _guiones(_parrafo(celda, "Año de establecimiento"), [datos.get("mantenimiento_navidena_anio"),
                                                             sup.get("ps_mantenimiento_navidena")])
        if datos.get("otro_programa_beneficiado") == "si":
            _marcar(_parrafo(celda, "Si ("))
            _guiones(_parrafo(celda, "Donde"), [datos.get("otro_programa_detalle")])
        elif datos.get("otro_programa_beneficiado") == "no":
            _marcar(_parrafo(celda, "No ("))
    elif programa == "capturando_carbono":
        celda = _celda(t, 6, 0)
        _guiones(_parrafo(celda, "Superficie total"), [f"{total} ha" if _hay(total) else None])
        _guiones(_parrafo(celda, "Superficie por tipo"), [sup.get("cc_maderable"), sup.get("cc_navidena"),
                                                          sup.get("cc_reforestacion")])

    # Hoja 2: comprobante de recepción y documentación presentada.
    t = tablas[5]
    _escribir(_celda(t, 0, 1), datos.get("predio_nombre"))
    _escribir(_celda(t, 1, 1), solicitud.municipio.nombre)
    _escribir(_celda(t, 2, 1), folio)
    entregados = {item["numero"] for item in checklist(
        sesion, solicitud.id, programa, tipo, datos) if item["entregado"] and item["aplica"]}
    t = tablas[6]
    for numero in range(1, 12):
        if numero in entregados:
            _escribir(_celda(t, numero, 1), "X")
    _firmas_501(sesion, solicitud, tablas, con_recepcion)
    _paginar_501(documento)
    return _guardar(documento)


# ---------- FO-PB-501-B (Manejo Forestal Sustentable) ----------
# Modalidad de apoyo -> renglón de «Concepto y modalidad a solicitar» que se marca.
RENGLON_501B = {1: "Maderable", 2: "PMF Combinado", 3: "Maderable", 4: "PMF Combinado", 5: "Maderable",
                6: "PMF Combinado", 7: "No Maderable", 8: "Documento Técnico Unificado", 9: "Unidades para",
                10: "Informe preventivo"}
# Requisito -> renglón de la tabla «IV. Documentación presentada».
DOCUMENTOS_501B = {"identificacion": 1, "curp": 2, "propiedad": 3, "acta_representacion": 4,
                   "acta_incorporacion": 5, "constitucion": 6, "representacion_legal": 7, "poligono_estudio": 8}


def _llenar_501b(sesion: Session, solicitud: Solicitud, folio: str, con_recepcion: bool = True) -> bytes:
    """Los datos del prestador de servicios forestales no se capturan todavía: quedan en blanco."""
    documento = Document(str(ruta_formato("fo-pb-501b")))
    tablas = documento.tables
    datos = solicitud.datos_501 or {}
    tipo = datos.get("tipo_persona", "")

    _escribir(_celda(tablas[0], 0, 0), _fecha(solicitud.recibida_en) if con_recepcion else "")
    _escribir(_celda(tablas[0], 0, 3), folio)

    t = tablas[1]
    celda = _celda(t, 1, 2)
    if tipo in TIPOS_PERSONA:
        _marcar(_parrafo(celda, "Propietario"), TIPOS_PERSONA.index(tipo))
    elif tipo == "otro":
        _agregar(_parrafo(celda, "Otro"), f" {datos.get('tipo_persona_otro', '')}")
    _escribir(_celda(t, 2, 2), datos.get("denominacion"))
    personas = datos.get("personas") or {}
    for fila, clave in zip((4, 5, 6, 7), ("solicitante", "secretario", "tesorero", "segunda_beneficiaria")):
        persona = personas.get(clave) or {}
        for columna, campo in ((1, "nombre"), (3, "primer_apellido"), (4, "segundo_apellido")):
            _escribir(_celda(t, fila, columna), persona.get(campo))
    for texto in dict.fromkeys(GRUPOS_EN_FORMATO.get(g) for g in datos.get("grupos") or []):
        parrafo = _parrafo(_celda(t, 8, 2), texto) if texto else None
        if parrafo is not None:
            _agregar(parrafo, f" ({MARCA})")

    t = tablas[2]
    _escribir(_celda(t, 2, 0), datos.get("predio_nombre"))
    _escribir(_celda(t, 4, 0), solicitud.municipio.nombre)
    _escribir(_celda(t, 4, 1), datos.get("poblacion_localidad"))
    _escribir(_celda(t, 4, 2), datos.get("superficie_total"))

    renglon = RENGLON_501B.get(programas.numero_modalidad(datos))
    parrafo = next((p for p in _parrafos(_celda(tablas[3], 1, 0)) if _texto(p).strip().startswith(renglon)),
                   None) if renglon else None
    if parrafo is not None:
        _marcar(parrafo)

    t = tablas[4]
    _escribir(_celda(t, 2, 1), datos.get("predio_nombre"))
    _escribir(_celda(t, 3, 1), solicitud.municipio.nombre)
    _escribir(_celda(t, 4, 1), folio)
    for item in checklist(sesion, solicitud.id, solicitud.programa.clave, tipo, datos):
        if item["entregado"] and item["aplica"] and item["clave"] in DOCUMENTOS_501B:
            _escribir(_celda(tablas[5], DOCUMENTOS_501B[item["clave"]], 1), "X")

    # Firmas: las personas capturadas al enviar; la Delegación, solo cuando ya recibió.
    if solicitud.enviada_en:
        claves = ("solicitante", "secretario", "tesorero") if tipo in ("nucleo_agrario", "sociedad", "otro") else (
            "solicitante", "segunda_beneficiaria", "")
        for columna, clave in zip((0, 2, 4), claves):
            nombre = _persona_501(datos, clave) if clave else ""
            if nombre:
                _firmar(_celda(tablas[6], 0, columna), nombre)
            else:
                _no_aplica(_celda(tablas[6], 0, columna))
        recepcion = sesion.scalar(select(Recepcion).where(Recepcion.solicitud_id == solicitud.id))
        if recepcion is not None and con_recepcion:
            _firmar(_celda(tablas[8], 1, 0), _nombre_cuenta(sesion.get(Usuario, recepcion.receptor_id)),
                    rotulo="Delegación Regional Forestal")
    return _guardar(documento)


# ---------- FO-PB-502 ----------
CAMPOS_502 = (  # (fila, columna, clave en datos_502)
    (3, 1, "primer_apellido"), (5, 1, "segundo_apellido"), (7, 1, "nombres"),
    (9, 10, "sexo"), (9, 20, "estado_civil"), (11, 1, "grado_estudios"),
    (13, 1, "tipo_identificacion"), (13, 20, "folio_identificacion"),
    (15, 1, "nacionalidad"), (17, 1, "entidad_nacimiento"), (19, 1, "curp"),
    (21, 1, "telefono_fijo"), (21, 18, "telefono_celular"), (23, 1, "correo_electronico"),
    (25, 1, "cuenta_red_social"), (29, 1, "calle"), (31, 1, "numero_exterior"),
    (31, 19, "numero_interior"), (33, 1, "entre_calle"), (33, 19, "y_calle"),
    (35, 1, "otra_referencia"), (35, 19, "colonia"), (37, 1, "localidad"), (37, 19, "municipio"),
    (39, 1, "entidad"), (39, 19, "codigo_postal"),
)


OPCIONALES_502 = ("telefono_fijo", "cuenta_red_social", "numero_interior", "entre_calle", "y_calle",
                  "otra_referencia")


def _llenar_502(sesion: Session, solicitud: Solicitud, folio: str) -> bytes:
    documento = Document(str(ruta_formato("fo-pb-502")))
    tablas = documento.tables
    datos = solicitud.datos_502 or {}
    _escribir(_celda(tablas[0], 0, 0), folio)
    _escribir(_celda(tablas[0], 0, 1), _folios_refrendo(solicitud.datos_501 or {}))
    # «Fecha del alta en el Programa» la asigna PROBOSQUE al recibir la solicitud.
    _escribir(_celda(tablas[0], 0, 2), _fecha(solicitud.recibida_en))
    t = tablas[1]
    _escribir(_celda(t, 9, 1), _fecha(datos.get("fecha_nacimiento")))
    for fila, columna, clave in CAMPOS_502:
        vacio = "N/A" if solicitud.enviada_en and clave in OPCIONALES_502 else ""
        _escribir(_celda(t, fila, columna), datos.get(clave) or vacio)
    lugar = datos.get("lugar_elaboracion", "")
    fecha = _fecha(datos.get("fecha_elaboracion"))
    _escribir(_celda(tablas[2], 1, 0), ", ".join(filter(None, [lugar, fecha])))
    if solicitud.enviada_en:
        _firmar(_celda(tablas[2], 1, 2), datos.get("nombre_beneficiario") or _nombre_cuenta(solicitud.solicitante))
    else:
        _escribir(_celda(tablas[2], 1, 2), datos.get("nombre_beneficiario"))
    return _guardar(documento)


def formato_lleno(sesion: Session, solicitud: Solicitud, clave: str,
                  con_recepcion: bool = True) -> tuple[str, bytes]:
    """Devuelve (nombre de archivo, contenido .docx) del formato pedido."""
    if clave not in CLAVES or ruta_formato(clave) is None:
        raise NoEncontrado("El formato no existe.")
    from app.servicios.solicitudes.servicio import folio_de

    registro = folio_de(sesion, solicitud.id) if con_recepcion else None
    folio = registro.valor if registro else ""
    # En MFS la Solicitud Única es el formato 501-B; la clave que piden las pantallas sigue siendo la misma.
    if clave == "fo-pb-501a" and solicitud.programa.clave == programas.MFS:
        clave = "fo-pb-501b"
    llenar = {"fo-pb-501a": _llenar_501, "fo-pb-501b": _llenar_501b}.get(clave)
    contenido = (llenar(sesion, solicitud, folio, con_recepcion) if llenar
                 else _llenar_502(sesion, solicitud, folio))
    nombre = next(f.archivo for f in FORMATOS if f.clave == clave).replace("_2026.docx", "")
    return f"{nombre}_{folio or solicitud.prefolio}.docx", contenido


def formato_para_descarga(sesion: Session, solicitud: Solicitud, clave: str, formato: str = "pdf",
                          disposicion: str = "attachment", con_recepcion: bool = True) -> Response:
    """El formato lleno como respuesta HTTP: PDF, o Word si `DESCARGA_WORD_ACTIVA` lo permite."""
    if formato != "pdf" and not obtener_configuracion().descarga_word_activa:
        raise NoEncontrado("La descarga en Word está desactivada.")
    nombre, contenido = formato_lleno(sesion, solicitud, clave, con_recepcion)
    tipo = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    if formato == "pdf":
        contenido = conversion.docx_a_pdf(contenido)
        nombre, tipo = f"{nombre.removesuffix('.docx')}.pdf", "application/pdf"
    return Response(contenido, media_type=tipo,
                    headers={"Content-Disposition": f'{disposicion}; filename="{nombre}"'})


@lru_cache
def formato_en_blanco_pdf(clave: str) -> bytes:
    """La plantilla oficial sin llenar, en PDF (se convierte una vez por arranque)."""
    return conversion.docx_a_pdf(_guardar(Document(str(ruta_formato(clave)))))
