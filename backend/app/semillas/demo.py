"""Datos de demostración (solo desarrollo). Todo está marcado como ficticio.

- 3 expedientes de ejemplo en dos regiones, para ver el alcance por delegación (HU-01).
- 3 publicaciones de ejemplo (vigente, vigente e histórica) con varios archivos de muestra (HU-02/HU-03).
"""
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo import tiempo
from app.semillas.pdf_demo import generar_docx_minimo, generar_pdf, generar_xlsx_minimo
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.catalogo.modelos import Programa, Region
from app.servicios.expedientes.modelos import Expediente
from app.servicios.juridico.modelos import PersonaIncumplida
from app.servicios.publicacion import servicio as publicaciones
from app.servicios.publicacion.modelos import Publicacion

EXPEDIENTES = [
    ("DEMO-0001", "capturando_carbono", "I", "Revisión documental (ficticio)"),
    ("DEMO-0002", "plantaciones_sustentables", "I", "Visita técnica (ficticio)"),
    ("DEMO-0003", "restauracion_hidrologico_forestal", "II", "Revisión documental (ficticio)"),
]


def cargar(sesion: Session) -> None:
    programas = {p.clave: p for p in sesion.scalars(select(Programa))}
    regiones = {r.clave: r for r in sesion.scalars(select(Region))}
    folios = {e.folio for e in sesion.scalars(select(Expediente))}
    for folio, programa, region, tramite in EXPEDIENTES:
        if folio not in folios:
            sesion.add(Expediente(folio=folio, programa_id=programas[programa].id,
                                  region_id=regiones[region].id, tramite=tramite))
    _publicaciones(sesion)
    _personas_incumplidas(sesion)


# Convocatorias de demostración: (programa, título, desde, hasta días respecto a hoy).
CONVOCATORIAS = [
    ("capturando_carbono", "Convocatoria Capturando Carbono (ejemplo ficticio)", -30, 90),
    ("plantaciones_sustentables", "Convocatoria Plantaciones Sustentables (ejemplo ficticio)", -10, 120),
    ("restauracion_hidrologico_forestal", "Convocatoria Restauración Hidrológico-Forestal (ejemplo ficticio)",
     -10, 120),
    ("servicios_ambientales_hidrologicos", "Convocatoria Servicios Ambientales (ejemplo ficticio, concluida)",
     -200, -20),
]
# Presupuesto y tarifa ficticios de las convocatorias vigentes (la concluida queda histórica).
PRIORIZACION = {
    "capturando_carbono": (Decimal("1000000"), Decimal("8000")),
    "plantaciones_sustentables": (Decimal("800000"), Decimal("6000")),
    "restauracion_hidrologico_forestal": (Decimal("1200000"), Decimal("10000")),
}
# CURP ficticias; la primera se usa en el escenario de demostración como solicitante no procedente.
INCUMPLIDAS = [
    ("DEMO000101HMCINC01", "Persona incumplida uno (ficticio)", "incumplimiento",
     "Incumplió el contrato de un apoyo anterior (dato ficticio).", True),
    ("DEMO000202MMCADE02", "Persona con adeudo dos (ficticio)", "adeudo",
     "Adeudo vigente con PROBOSQUE (dato ficticio).", True),
    ("DEMO000303HMCINC03", "Persona incumplida tres (ficticio)", "incumplimiento",
     "Apoyo no comprobado (dato ficticio).", True),
    ("DEMO000404MMCADE04", "Persona con adeudo ya liquidado (ficticio)", "adeudo",
     "Adeudo liquidado: ya no está vigente (dato ficticio).", False),
]


def _publicaciones(sesion: Session, solo: set[str] | None = None) -> None:
    direccion = sesion.scalar(select(Usuario).where(Usuario.correo == "direccion.general@probosque.test"))
    hoy = tiempo.fecha_hoy()
    programas = {p.clave: p for p in sesion.scalars(select(Programa))}
    for clave, titulo, desde, hasta in CONVOCATORIAS:
        if solo is not None and clave not in solo:
            continue
        ya_hay = sesion.scalar(select(Publicacion.id).where(
            Publicacion.programa_id == programas[clave].id).limit(1))
        if ya_hay is not None:
            continue
        pdf = generar_pdf(titulo, ["Documento de ejemplo generado por el sistema.",
                                   "Aquí va el PDF real con reglas, requisitos y formatos.",
                                   "Datos ficticios: no tienen validez oficial."])
        publicacion = publicaciones.crear(
            sesion, usuario_id=direccion.id, programa_clave=clave, titulo=titulo,
            vigencia_inicio=hoy + timedelta(days=desde), vigencia_fin=hoy + timedelta(days=hasta),
            nombre_pdf="ejemplo.pdf", contenido_pdf=pdf, publicar=False,
        )
        publicaciones.agregar_archivo(
            sesion, publicacion, usuario_id=direccion.id,
            nombre_original="reglas-de-operacion.docx",
            contenido=generar_docx_minimo("Reglas de operación"),
            tipo="reglas_operacion", etiqueta="Reglas de operación",
        )
        publicaciones.agregar_archivo(
            sesion, publicacion, usuario_id=direccion.id,
            nombre_original="formato-anexo.xlsx",
            contenido=generar_xlsx_minimo("Formato de apoyo"),
            tipo="otro", etiqueta="Formato de apoyo",
        )
        publicaciones.publicar_borrador(sesion, publicacion.id, direccion.id)
    # Presupuesto y tarifa para las convocatorias vigentes que todavía no los tienen.
    for clave, (presupuesto, tarifa) in PRIORIZACION.items():
        if solo is not None and clave not in solo:
            continue
        vigente = sesion.scalar(select(Publicacion).where(
            Publicacion.programa_id == programas[clave].id, Publicacion.publicada_en.is_not(None),
            Publicacion.presupuesto_total.is_(None)).order_by(Publicacion.id.desc()))
        if vigente is not None and publicaciones.estado_de(vigente) == "vigente":
            vigente.presupuesto_total, vigente.tarifa_por_ha = presupuesto, tarifa
    sesion.flush()


def _personas_incumplidas(sesion: Session) -> None:
    existentes = {p.identificador for p in sesion.scalars(select(PersonaIncumplida))}
    for identificador, nombre, tipo, motivo, vigente in INCUMPLIDAS:
        if identificador not in existentes:
            sesion.add(PersonaIncumplida(identificador=identificador, nombre=nombre, tipo=tipo,
                                         motivo=motivo, vigente=vigente))
    sesion.flush()
