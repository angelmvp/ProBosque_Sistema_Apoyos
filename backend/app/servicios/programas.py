"""Datos propios de Servicios Ambientales Hidrológicos (SAH) y Manejo Forestal Sustentable (MFS).

Fuentes: Reglas de Operación 2026 de ambos programas y Convocatoria 2026 (Gaceta del Gobierno, 27 de enero de 2026).
Los dos se prenden con el interruptor `PROGRAMAS_SAH_MFS_ACTIVOS`; apagado, el portal solo atiende CC, PS y RHF.
"""
from dataclasses import dataclass
from decimal import Decimal

from app.nucleo.configuracion import obtener_configuracion

SAH = "servicios_ambientales_hidrologicos"
MFS = "manejo_forestal_sustentable"
NUEVOS = (SAH, MFS)


def activos() -> bool:
    return obtener_configuracion().programas_sah_mfs_activos


# ---------- SAH ----------
MINIMO_HA_SAH = Decimal("20")  # RO SAH 8.1.1.1 y Convocatoria 2026


@dataclass(frozen=True)
class Cuenca:
    nombre: str
    tarifa: Decimal
    tarifa_fsc: Decimal
    tope_ha: Decimal
    tope_ha_fsc: Decimal


# RO SAH 7.1.1. La cuenca la elige el técnico en su dictamen (decisión del equipo, por confirmar con el área).
CUENCAS = {
    "alta": Cuenca("Cuenca alta (captación, prioridad 1)", Decimal("3500"), Decimal("3600"),
                   Decimal("400"), Decimal("450")),
    "media_baja": Cuenca("Cuenca media y baja (almacenamiento y descarga, prioridad 2)", Decimal("1500"),
                         Decimal("1700"), Decimal("300"), Decimal("300")),
}

# Tabla de puntaje de la RO SAH 8.1.1.1 (100 puntos). La publicada salta del criterio 9 al 12.
# (clave, criterio, ((opción, rótulo, puntos), ...)). Estos los captura el técnico dictaminador.
CRITERIOS_SAH = (
    ("cobertura", "Cobertura forestal", (
        ("templado", "Bosque templado, cobertura de 50 a 100 %", 8),
        ("tropical", "Bosque tropical caducifolio, cobertura de 40 a 100 %", 5),
        ("semiarida", "Vegetación de zonas semiáridas, cobertura de 40 a 100 %", 3))),
    ("apoyo_anterior", "Recibió apoyos de protección, restauración o fomento forestal el año anterior", (
        ("no", "No", 5), ("si", "Sí", 3))),
    ("pago_psa", "Recibe pago por servicios ambientales hidrológicos", (("no", "No", 5), ("si", "Sí", 3))),
    ("tala", "Tala clandestina en la superficie propuesta", (("no", "No", 8), ("si", "Sí", 5))),
    ("plagas", "Plagas o enfermedades forestales", (("no", "No", 5), ("si", "Sí", 3))),
    ("agua", "Corrientes o cuerpos de agua en el predio", (
        ("permanentes", "Ríos o arroyos permanentes", 10),
        ("intermitentes", "Cuerpos de agua o corrientes intermitentes", 7),
        ("ninguno", "Ninguno de los anteriores", 5))),
    ("anp", "Área Natural Protegida (ANP)", (
        ("federal", "ANP de carácter federal", 10), ("estatal", "Parque o reserva estatal", 7),
        ("amortiguamiento", "Al menos 50 % en la zona de amortiguamiento", 5), ("ninguna", "Fuera de ANP", 0))),
    ("deforestacion", "Riesgo de deforestación (INECC 2018)", (
        ("alto", "Muy alto o alto", 10), ("medio", "Medio", 7), ("bajo", "Bajo o muy bajo", 5))),
    ("apcrma", "Área prioritaria de captación y recarga de acuíferos", (
        ("alta", "Alta o muy alta", 10), ("baja", "Baja o moderada", 5))),
    ("acuifero", "Acuífero (CONAGUA)", (("deficit", "Con déficit", 10), ("disponibilidad", "Con disponibilidad", 5))),
)
# Criterios 7 y 14: los calcula el sistema con la solicitud y los documentos validados.
PUNTOS_VULNERABLE = (5, 3)   # sí, no
PUNTOS_CERTIFICADO = (14, 5)  # sí, no


# ---------- MFS, concepto Estudios Técnicos Forestales (certificación FSC fuera de alcance) ----------
@dataclass(frozen=True)
class Modalidad:
    nombre: str
    monto: Decimal
    mas_de_ha: Decimal | None = None  # superficie: mayor que
    hasta_ha: Decimal | None = None   # superficie: menor o igual que
    estudio: str = "Programa de Manejo Forestal"  # de qué es la bitácora del entregable


_PMF = "Programa de Manejo Forestal Maderable"
_AMBOS = _PMF + " y Estudio Técnico no Maderable"
# RO MFS 7.2. En las modalidades 5 y 6 la convocatoria dice «más de 7 ha» y los requisitos «más de 10»: se usa 7.
MODALIDADES_MFS = {
    1: Modalidad(_PMF + " (más de 250 ha)", Decimal("165000"), Decimal("250")),
    2: Modalidad(_AMBOS + " (más de 250 ha)", Decimal("175000"), Decimal("250")),
    3: Modalidad(_PMF + " (más de 95 y hasta 250 ha)", Decimal("65000"), Decimal("95"), Decimal("250")),
    4: Modalidad(_AMBOS + " (más de 95 y hasta 250 ha)", Decimal("75000"), Decimal("95"), Decimal("250")),
    5: Modalidad(_PMF + " (más de 7 y hasta 95 ha)", Decimal("30000"), Decimal("7"), Decimal("95")),
    6: Modalidad(_AMBOS + " (más de 7 y hasta 95 ha)", Decimal("30000"), Decimal("7"), Decimal("95")),
    7: Modalidad("Estudio Técnico para Recursos Forestales no Maderables", Decimal("25000"),
                 estudio="Estudio Técnico no Maderable"),
    8: Modalidad("Documento Técnico Unificado de Aprovechamiento Forestal Maderable", Decimal("175000"),
                 estudio="Documento Técnico Unificado"),
    9: Modalidad("Unidad de Manejo de Vida Silvestre (UMA)", Decimal("30000"), estudio="UMA"),
    10: Modalidad("Informe Preventivo", Decimal("30000"), estudio="Informe Preventivo"),
}


def numero_modalidad(datos_501: dict | None) -> int | None:
    try:
        numero = int((datos_501 or {}).get("mfs_modalidad") or 0)
    except (TypeError, ValueError):
        return None
    return numero if numero in MODALIDADES_MFS else None


def modalidad_de(datos_501: dict | None) -> Modalidad | None:
    return MODALIDADES_MFS.get(numero_modalidad(datos_501))


def entregable_de(modalidad: Modalidad) -> str:
    """RO MFS 8.1.7 m): bitácora de autorización o resolutivo."""
    return f"Bitácora de autorización o resolutivo del {modalidad.estudio}"
