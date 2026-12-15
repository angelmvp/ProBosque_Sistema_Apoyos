"""Fundamento legal de los dictámenes técnico y jurídico (corrección del profesor).

Los artículos son los que citan las Reglas de Operación 2026 de CC, PS, RHF, SAH y MFS (Gaceta del Gobierno,
27 de enero de 2026). Lo debe validar la Unidad Jurídica.
"""
from app.nucleo.configuracion import obtener_configuracion

# Programas cuyas Reglas de Operación se revisaron: el numeral 8.1.1 trae los criterios y requisitos.
CON_NUMERAL = ("capturando_carbono", "plantaciones_sustentables", "restauracion_hidrologico_forestal",
               "servicios_ambientales_hidrologicos", "manejo_forestal_sustentable")


def fundamento_manual_activo() -> bool:
    """Interruptor FUNDAMENTO_MANUAL_ACTIVO: apagado, no se pide ni se imprime el fundamento escrito a mano."""
    return obtener_configuracion().fundamento_manual_activo


def fundamento_legal(programa_clave: str, programa_nombre: str) -> str:
    reglas = f"las Reglas de Operación del Programa {programa_nombre}"
    if programa_clave in CON_NUMERAL:
        reglas = (f"el numeral 8.1.1 de {reglas}, publicadas en el Periódico Oficial «Gaceta del Gobierno» "
                  "el 27 de enero de 2026")
    return ("Con fundamento en los artículos 3.13, 3.17, 3.18, 3.70 y 3.93 del Código para la Biodiversidad "
            "del Estado de México; 1, 3, 4, 6 y 10, fracciones II y XVI, del Reglamento Interno de la "
            f"Protectora de Bosques del Estado de México; y en {reglas}.")
