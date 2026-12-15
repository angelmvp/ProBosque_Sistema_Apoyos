"""Datos de catálogo: programas, regiones (Delegaciones Regionales Forestales) y municipios.

Los 125 municipios del Estado de México. Los 80 primeros los proporcionó el equipo con su Delegación; los otros 45
(2026-12-13) se asignaron a la Delegación geográficamente más cercana, por confirmar con el equipo.
Domicilio, teléfono y horario de cada delegación: por confirmar.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.servicios import programas as otros_programas
from app.servicios.catalogo.modelos import Municipio, Programa, Region
from app.servicios.solicitudes.modelos import RegistroRefrendo

# Claves cortas de folio. SAH, MFS y PEG son propuesta, por confirmar con el equipo.
CLAVES_CORTAS = {
    "capturando_carbono": "CC",
    "plantaciones_sustentables": "PS",
    "restauracion_hidrologico_forestal": "RHF",
    "servicios_ambientales_hidrologicos": "SAH",
    "manejo_forestal_sustentable": "MFS",
    "guardabosques": "PEG",
}

PROGRAMAS = [
    ("capturando_carbono", "Capturando Carbono", True),
    ("manejo_forestal_sustentable", "Manejo Forestal Sustentable", False),
    ("restauracion_hidrologico_forestal", "Restauración Hidrológico-Forestal", True),
    ("servicios_ambientales_hidrologicos", "Servicios Ambientales Hidrológicos", False),
    ("plantaciones_sustentables", "Plantaciones Sustentables", True),
    ("guardabosques", "Programa Estatal de Guardabosques", False),
]

REGIONES = [
    ("I", "Región I Toluca", "Zona central del valle",
     # Cuautitlán va aquí solo para la prueba manual (2026-12-09); su Delegación real está por confirmar.
     "Toluca, Metepec, Lerma, Ocoyoacac, Otzolotepec, Temoaya, Xonacatlán, Almoloya de Juárez, Calimaya, Tianguistenco, Xalatlaco, Huixquilucan, Cuautitlán, Almoloya del Río, Atizapán, Capulhuac, Chapultepec, Joquicingo, Mexicaltzingo, Rayón, San Antonio la Isla, San Mateo Atenco, Tenango del Valle, Texcalyacac, Zinacantepec"),
    ("II", "Región II Valle de Bravo", "Poniente de la entidad",
     "Valle de Bravo, Amanalco, Donato Guerra, Villa de Allende, Villa Victoria, Ixtapan del Oro, Santo Tomás, Otzoloapan, Zacazonapan"),
    ("III", "Región III Tejupilco", "Sur del estado",
     "Tejupilco, Amatepec, Tlatlaya, Luvianos, San Simón de Guerrero, Temascaltepec"),
    ("IV", "Región IV Coatepec Harinas / Tenancingo", "Zona sur-centro",
     "Coatepec Harinas, Tenancingo, Villa Guerrero, Ixtapan de la Sal, Tonatico, Malinalco, Ocuilan, Zumpahuacán, Texcaltitlán, Sultepec, Zacualpan, Almoloya de Alquisiras"),
    ("V", "Región V Atlacomulco", "Norte de la entidad",
     "Atlacomulco, Acambay, El Oro, Temascalcingo, Jocotitlán, San Felipe del Progreso, San José del Rincón, Ixtlahuaca, Jiquipilco"),
    ("VI", "Región VI Jilotepec", "Extremo norte y norponiente",
     "Jilotepec, Aculco, Polotitlán, Soyaniquilpan, Timilpan, Chapa de Mota, Morelos, Villa del Carbón"),
    ("VII", "Región VII Naucalpan / Cuautitlán", "Zona metropolitana norponiente",
     "Naucalpan, Nicolás Romero, Atizapán de Zaragoza, Isidro Fabela, Jilotzingo, Tepotzotlán, Huehuetoca, Apaxco, Coacalco de Berriozábal, Coyotepec, Cuautitlán Izcalli, Ecatepec de Morelos, Hueypoxtla, Jaltenco, Melchor Ocampo, Nextlalpan, Tecámac, Teoloyucan, Tequixquiac, Tlalnepantla de Baz, Tonanitla, Tultepec, Tultitlán, Zumpango"),
    ("VIII", "Región VIII Texcoco", "Oriente y nororiente del valle",
     "Texcoco, Tepetlaoxtoc, Acolman, Otumba, Axapusco, Nopaltepec, Temascalapa, Atenco, Chiautla, Chicoloapan, Chiconcuac, Chimalhuacán, La Paz, Nezahualcóyotl, Papalotla, San Martín de las Pirámides, Teotihuacán, Tezoyuca"),
    ("IX", "Región IX Amecameca", "Región de los volcanes (zona suroriente)",
     "Amecameca, Tlalmanalco, Chalco, Ixtapaluca, Atlautla, Ecatzingo, Ozumba, Tepetlixpa, Juchitepec, Ayapango, Tenango del Aire, Temamatla, Cocotitlán, Valle de Chalco Solidaridad"),
]


# Registros previos ficticios para probar el número de refrendo (CURP de los usuarios de prueba).
REGISTROS_REFRENDO = [
    (2023, "REF-2023-0001", "AAAA000000HDFBBB01", "Sofía Prueba Ejemplo", "capturando_carbono", "Predio El Roble", "5", "Toluca"),
    (2024, "REF-2024-0001", "AAAA000000HDFBBB01", "Sofía Prueba Ejemplo", "capturando_carbono", "Predio El Roble", "5", "Toluca"),
    (2025, "REF-2025-0001", "AAAA000000HDFBBB01", "Sofía Prueba Ejemplo", "capturando_carbono", "Predio El Roble", "5", "Toluca"),
    (2024, "REF-2024-0002", "BBBB000000HDFCCC02", "Saúl Prueba Ejemplo", "plantaciones_sustentables", "Predio La Loma", "8", "Valle de Bravo"),
    (2025, "REF-2025-0002", "BBBB000000HDFCCC02", "Saúl Prueba Ejemplo", "plantaciones_sustentables", "Predio La Loma", "8", "Valle de Bravo"),
]


def cargar_registros_refrendo(sesion: Session) -> None:
    existentes = {(r.anio, r.folio) for r in sesion.scalars(select(RegistroRefrendo))}
    for anio, folio, curp, nombre, programa, predio, ha, municipio in REGISTROS_REFRENDO:
        if (anio, folio) not in existentes:
            sesion.add(RegistroRefrendo(anio=anio, folio=folio, curp=curp, nombre=nombre, programa_clave=programa,
                                        predio=predio, superficie_ha=ha, municipio=municipio))
    sesion.flush()


def cargar(sesion: Session) -> None:
    existentes = {p.clave for p in sesion.scalars(select(Programa))}
    for orden, (clave, nombre, solicitud_en_linea) in enumerate(PROGRAMAS, start=1):
        solicitud_en_linea = solicitud_en_linea or (clave in otros_programas.NUEVOS and otros_programas.activos())
        if clave not in existentes:
            sesion.add(Programa(clave=clave, nombre=nombre, orden=orden,
                                solicitud_en_linea=solicitud_en_linea,
                                clave_corta=CLAVES_CORTAS.get(clave)))
        else:
            existente = sesion.scalar(select(Programa).where(Programa.clave == clave))
            existente.solicitud_en_linea = solicitud_en_linea
            existente.clave_corta = existente.clave_corta or CLAVES_CORTAS.get(clave)
    regiones = {r.clave: r for r in sesion.scalars(select(Region))}
    municipios = {m.nombre for m in sesion.scalars(select(Municipio))}
    for clave, nombre, descripcion, lista in REGIONES:
        region = regiones.get(clave)
        if region is None:
            region = Region(clave=clave, nombre=nombre, descripcion=descripcion)
            sesion.add(region)
            sesion.flush()
        for municipio in (m.strip() for m in lista.split(",")):
            if municipio not in municipios:
                sesion.add(Municipio(nombre=municipio, region_id=region.id))
    sesion.flush()
    cargar_registros_refrendo(sesion)
