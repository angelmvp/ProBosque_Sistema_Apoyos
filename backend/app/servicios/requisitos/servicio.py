"""Catálogos y checklist documental de solicitudes."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.servicios.requisitos.modelos import (
    ConceptoSuperficie, DocumentoSolicitud, GrupoPrioritario, Requisito, SolicitudGrupo,
    SuperficieSolicitud,
)

GRUPOS = (
    "Mujeres",
    "Pueblos y comunidades indígenas",
    "Personas que se autoreconocen como afromexicanas",
    "Personas con enfermedades crónico degenerativas",
    "Víctimas u ofendidas en delitos con perspectiva de género",
    "Personas repatriadas",
    "Mujeres cuidadoras de hijas e hijos menores de mujeres privadas de la libertad",
    "Ninguno",
)
NINGUNO = "Ninguno"
# Conceptos con año: la posición (0, 1, 2) corresponde a los tres años previos a la convocatoria.
CONCEPTOS_CON_ANIO = {
    "rhf_preservacion_2023": 0, "rhf_preservacion_2024": 1, "rhf_preservacion_2025": 2,
    "ps_mantenimiento_2023": 0, "ps_mantenimiento_2024": 1, "ps_mantenimiento_2025": 2,
}


def anios_previos(anio_convocatoria: int) -> list[int]:
    """Los tres años previos a la convocatoria (2026 -> 2023, 2024, 2025)."""
    return [anio_convocatoria - 3, anio_convocatoria - 2, anio_convocatoria - 1]


def nombre_concepto(clave: str, nombre: str, anio_convocatoria: int | None) -> str:
    if anio_convocatoria is None or clave not in CONCEPTOS_CON_ANIO:
        return nombre
    anio_base = clave.rsplit("_", 1)[1]
    return nombre.replace(anio_base, str(anios_previos(anio_convocatoria)[CONCEPTOS_CON_ANIO[clave]]))


def guardar_grupos(sesion: Session, solicitud_id: int, nombres: list[str]) -> None:
    """Cada grupo marcado es un registro independiente (base de la ponderación de HU-13)."""
    from app.nucleo.excepciones import DatosInvalidos

    catalogo = {g.nombre: g for g in sesion.scalars(select(GrupoPrioritario))}
    desconocidos = [n for n in nombres if n not in catalogo]
    if desconocidos:
        raise DatosInvalidos("Grupo no válido.", [{"campo": "datos_501.grupos",
                                                    "mensaje": f"Grupo no válido: {desconocidos[0]}."}])
    actuales = {r.grupo_id: r for r in sesion.scalars(
        select(SolicitudGrupo).where(SolicitudGrupo.solicitud_id == solicitud_id))}
    deseados = {catalogo[n].id for n in nombres}
    for grupo_id, registro in actuales.items():
        if grupo_id not in deseados:
            sesion.delete(registro)
    for grupo_id in deseados - set(actuales):
        sesion.add(SolicitudGrupo(solicitud_id=solicitud_id, grupo_id=grupo_id))


REQUISITOS = (
    (1, "identificacion", "Identificación oficial vigente con fotografía",
     "Si no trae domicilio: comprobante de domicilio con antigüedad máxima de 3 meses",
     "identidad_representacion", (), (), True),
    (2, "curp", "CURP actualizada", "", "identidad_representacion", (), (), True),
    (3, "registro_502", "FO-PB-502 Registro de información",
     "Se completa en línea en el paso 2", "identidad_representacion", (), (), True),
    (4, "propiedad", "Documento de propiedad o posesión", "",
     "propiedad_modalidad", (), (), True),
    (5, "acta_incorporacion", "Ejidos y comunidades: acta de asamblea de incorporación",
     "Inscrita o presentada para trámite ante el RAN", "propiedad_modalidad", (),
     ("nucleo_agrario",), True),
    (6, "acta_representacion", "Ejidos y comunidades: acta de elección de órganos de representación",
     "O credenciales vigentes del RAN", "identidad_representacion", (),
     ("nucleo_agrario",), True),
    (7, "constitucion", "Personas jurídicas colectivas: constitución protocolizada",
     "Con facultades de administración", "identidad_representacion", (),
     ("sociedad",), True),
    (8, "representacion_legal", "Representante legal: documento de representación",
     "Poder notarial u otro documento que acredite a tu representante, con facultades de "
     "administración y/o dominio. Solo si alguien hace el trámite en tu nombre",
     "identidad_representacion", (), (), True),
    (9, "proyecto_rhf", "Proyecto Técnico de Restauración Forestal Integral",
     "Restauración Hidrológico-Forestal", "programa",
     ("restauracion_hidrologico_forestal",), (), True),
    (10, "registro_plantacion", "Registro de plantación o constancia de trámite",
     "Constancia de que tu plantación está inscrita en el Registro Forestal Nacional; si aún no "
     "la tienes, el acuse de que el trámite de registro está en proceso. Se pide en Capturando "
     "Carbono y, en Plantaciones Sustentables, solo si declaraste mantenimiento de plantación navideña",
     "programa", ("capturando_carbono", "plantaciones_sustentables"), (), True),
    (11, "certificado_manejo", "Certificado del Manejo Forestal (FSC)",
     "Solo si tu predio está certificado: con él la tarifa por hectárea es mayor",
     "programa", ("servicios_ambientales_hidrologicos",), (), False),
    (12, "poligono_estudio", "Polígono del área a estudiar, georreferenciado",
     "Plano en PDF del polígono donde se propone realizar el estudio técnico",
     "programa", ("manejo_forestal_sustentable",), (), True),
)

CONCEPTOS = (
    ("cc_maderable", "Plantación forestal comercial maderable", "capturando_carbono"),
    ("cc_navidena", "Plantación forestal comercial navideña", "capturando_carbono"),
    ("cc_reforestacion", "Reforestación", "capturando_carbono"),
    ("rhf_modalidad_uno", "Restauración Forestal Integral, modalidad uno",
     "restauracion_hidrologico_forestal"),
    ("rhf_modalidad_dos", "Restauración Forestal Integral, modalidad dos",
     "restauracion_hidrologico_forestal"),
    ("rhf_bosques_agua", "Bosques de Agua", "restauracion_hidrologico_forestal"),
    ("rhf_preservacion_2023", "Preservación de reforestaciones establecidas 2023",
     "restauracion_hidrologico_forestal"),
    ("rhf_preservacion_2024", "Preservación de reforestaciones establecidas 2024",
     "restauracion_hidrologico_forestal"),
    ("rhf_preservacion_2025", "Preservación de reforestaciones establecidas 2025",
     "restauracion_hidrologico_forestal"),
    ("ps_maderable", "Plantación forestal comercial maderable", "plantaciones_sustentables"),
    ("ps_navidena", "Plantación forestal comercial navideña", "plantaciones_sustentables"),
    ("ps_agave", "Agave", "plantaciones_sustentables"),
    ("ps_celulosico", "Celulósico", "plantaciones_sustentables"),
    ("ps_dendroenergeticos", "Dendroenergéticos", "plantaciones_sustentables"),
    ("ps_follaje", "Follaje", "plantaciones_sustentables"),
    ("ps_biocombustible", "Biocombustible", "plantaciones_sustentables"),
    ("ps_agroforestal", "Agroforestal", "plantaciones_sustentables"),
    ("ps_otros", "Otros", "plantaciones_sustentables"),
    ("ps_mantenimiento_2023", "Mantenimiento de plantaciones forestales comerciales 2023",
     "plantaciones_sustentables"),
    ("ps_mantenimiento_2024", "Mantenimiento de plantaciones forestales comerciales 2024",
     "plantaciones_sustentables"),
    ("ps_mantenimiento_2025", "Mantenimiento de plantaciones forestales comerciales 2025",
     "plantaciones_sustentables"),
    ("ps_mantenimiento_navidena", "Mantenimiento de plantaciones navideñas",
     "plantaciones_sustentables"),
    ("psahem_superficie", "Superficie a incorporar", "servicios_ambientales_hidrologicos"),
    ("psahem_concurrente", "Superficie con fondos concurrentes PSA-CONAFOR",
     "servicios_ambientales_hidrologicos"),
    ("mfs_superficie", "Superficie del estudio técnico", "manejo_forestal_sustentable"),
)


def asegurar_catalogo(sesion: Session) -> None:
    existentes = {r.clave: r for r in sesion.scalars(select(Requisito))}
    for orden, (numero, clave, nombre, descripcion, grupo, programas, tipos, obligatorio) in enumerate(
        REQUISITOS, 1
    ):
        requisito = existentes.get(clave)
        if requisito is None:
            requisito = Requisito(clave=clave)
            sesion.add(requisito)
        requisito.numero = numero
        requisito.nombre = nombre
        requisito.descripcion = descripcion
        requisito.grupo = grupo
        requisito.programas = list(programas)
        requisito.tipos_persona = list(tipos)
        requisito.obligatorio = obligatorio
        requisito.orden = orden

    grupos_existentes = {g.nombre: g for g in sesion.scalars(select(GrupoPrioritario))}
    for orden, nombre in enumerate(GRUPOS, 1):
        grupo = grupos_existentes.get(nombre)
        if grupo is None:
            grupo = GrupoPrioritario(nombre=nombre)
            sesion.add(grupo)
        grupo.orden = orden
        grupo.excluyente = nombre == NINGUNO

    conceptos_existentes = {
        concepto.clave: concepto for concepto in sesion.scalars(select(ConceptoSuperficie))
    }
    for orden, (clave, nombre, programa) in enumerate(CONCEPTOS, 1):
        concepto = conceptos_existentes.get(clave)
        if concepto is None:
            concepto = ConceptoSuperficie(clave=clave)
            sesion.add(concepto)
        concepto.nombre = nombre
        concepto.programa_clave = programa
        concepto.orden = orden
    sesion.flush()


def checklist(sesion: Session, solicitud_id: int, programa_clave: str = "",
              tipo_persona: str = "", datos_501: dict | None = None) -> list[dict]:
    asegurar_catalogo(sesion)
    requisitos = list(sesion.scalars(select(Requisito).order_by(Requisito.orden)))
    entregados = {
        d.requisito_id: d for d in sesion.scalars(
            select(DocumentoSolicitud).where(DocumentoSolicitud.solicitud_id == solicitud_id)
        )
    }
    archivo_por_id = {}
    if entregados:
        from app.servicios.archivos.modelos import Archivo
        archivo_por_id = {
            archivo.id: archivo for archivo in sesion.scalars(
                select(Archivo).where(Archivo.id.in_(
                    [d.archivo_id for d in entregados.values() if d.archivo_id]
                ))
            )
        }
    superficies = (datos_501 or {}).get("superficies", {})
    if not isinstance(superficies, dict):
        superficies = {}
    try:
        mantenimiento_navidena = float(superficies.get("ps_mantenimiento_navidena", 0) or 0) > 0
    except (TypeError, ValueError):
        mantenimiento_navidena = False
    return [{
        "clave": requisito.clave,
        "numero": requisito.numero,
        "nombre": requisito.nombre,
        "descripcion": requisito.descripcion,
        "grupo": requisito.grupo,
        "obligatorio": requisito.obligatorio,
        "aplica": (
            (not requisito.programas or programa_clave in requisito.programas)
            and (not requisito.tipos_persona or tipo_persona in requisito.tipos_persona)
            # El documento 8 solo se pide si la persona declaró que tiene representante legal.
            and not (requisito.clave == "representacion_legal"
                     and (datos_501 or {}).get("representante_legal") != "si")
            and not (
                requisito.clave == "registro_plantacion"
                and programa_clave == "plantaciones_sustentables"
                and not mantenimiento_navidena
            )
        ),
        "entregado": bool(entregados.get(requisito.id) and entregados[requisito.id].entregado),
        "observacion": entregados.get(requisito.id).observacion if entregados.get(requisito.id) else "",
        "resultado": entregados.get(requisito.id).resultado if entregados.get(requisito.id) else None,
        "revisado_en": entregados.get(requisito.id).revisado_en if entregados.get(requisito.id) else None,
        "archivo_id": entregados.get(requisito.id).archivo_id if entregados.get(requisito.id) else None,
        "archivo_nombre": (
            archivo_por_id[entregados[requisito.id].archivo_id].nombre_original
            if entregados.get(requisito.id) and entregados[requisito.id].archivo_id in archivo_por_id
            else None
        ),
        "archivo_tamano": (
            archivo_por_id[entregados[requisito.id].archivo_id].tamano_bytes
            if entregados.get(requisito.id) and entregados[requisito.id].archivo_id in archivo_por_id
            else None
        ),
        "url_archivo": (
            f"/api/solicitudes/{solicitud_id}/documentos/{requisito.clave}/archivo"
            if entregados.get(requisito.id) and entregados[requisito.id].archivo_id
            else None
        ),
    } for requisito in requisitos]


def faltantes(sesion: Session, solicitud_id: int, programa_clave: str = "",
              tipo_persona: str = "", datos_501: dict | None = None) -> list[dict]:
    return [item for item in checklist(sesion, solicitud_id, programa_clave, tipo_persona, datos_501)
            if item["aplica"] and item["obligatorio"] and not item["entregado"]]


def guardar_superficies(sesion: Session, solicitud_id: int, datos_501: dict,
                        programa_clave: str) -> None:
    from app.nucleo.excepciones import DatosInvalidos

    superficies = datos_501.get("superficies", {})
    if not isinstance(superficies, dict):
        raise DatosInvalidos(
            "Las superficies deben enviarse como conceptos y hectáreas.",
            [{"campo": "datos_501.superficies", "mensaje": "Formato de superficies no válido."}],
        )
    conceptos = {c.clave: c for c in sesion.scalars(select(ConceptoSuperficie))}
    permitidos = {clave for clave, concepto in conceptos.items()
                  if concepto.programa_clave == programa_clave}
    desconocidos = set(superficies) - permitidos
    if desconocidos:
        clave = sorted(desconocidos)[0]
        raise DatosInvalidos(
            "El concepto de superficie no corresponde al programa seleccionado.",
            [{"campo": f"datos_501.superficies.{clave}",
              "mensaje": "Concepto no válido para el programa."}],
        )
    actuales = {
        s.concepto_id: s for s in sesion.scalars(
            select(SuperficieSolicitud).where(SuperficieSolicitud.solicitud_id == solicitud_id)
        )
    }
    for clave, concepto in conceptos.items():
        if clave not in permitidos:
            continue
        valor = superficies.get(clave)
        registro = actuales.get(concepto.id)
        if valor in (None, ""):
            if registro is not None:
                sesion.delete(registro)
            continue
        try:
            hectareas = float(valor)
            if hectareas < 0:
                raise ValueError
        except (TypeError, ValueError):
            raise DatosInvalidos(
                "Ingresa superficies numéricas no negativas.",
                [{"campo": f"datos_501.superficies.{clave}",
                  "mensaje": "Ingresa una superficie válida y no negativa."}],
            )
        if registro is None:
            registro = SuperficieSolicitud(solicitud_id=solicitud_id, concepto_id=concepto.id,
                                           hectareas=hectareas)
            sesion.add(registro)
        else:
            registro.hectareas = hectareas
