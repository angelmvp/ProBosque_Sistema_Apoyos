"""Herramienta de demostración (no es parte del sistema): igual que `acompanantes`, pero con personas del catálogo de
incumplidas, para ver cómo se detienen en el dictamen jurídico.

    docker compose exec backend python -m app.semillas.acompanantes_incumplidas [cc|ps|rhf]

Usa el mismo menú y los mismos pasos que `acompanantes`; solo cambian las personas:
  - `solicitante5`: CURP con adeudo vigente (DEMO000202MMCADE02).
  - `solicitante6`: CURP en el listado de incumplidas (DEMO000101HMCINC01).
Al llegar al dictamen jurídico, el sistema precarga la marca de impedimento y el paso emite «no procede»; ahí
terminan. Para comparar, la persona del adeudo ya liquidado (DEMO000404MMCADE04) no tiene impedimento: se puede
capturar a mano con cualquier solicitante libre.

Si `solicitante5` o `solicitante6` ya tienen solicitud en la convocatoria vigente (por ejemplo, por el flujo de
demostración o el expediente repetidor), esas filas muestran la solicitud que ya existe. Todo es ficticio.
"""
import sys

from app.nucleo import base_datos
from app.semillas import acompanantes, demo

# La CURP y la clave de elector coinciden entre sí (fecha y sexo). Mismos municipios de la Delegación Toluca.
INCUMPLIDAS = (
    {"usuario": "solicitante5", "municipio": "Toluca", "predio": "Predio El Sauz (prueba)", "centro": (19.2870, -99.6600),
     "curp": "DEMO000202MMCADE02", "clave_elector": "ADEUDO00020215M200", "nacimiento": "2000-02-02", "sexo": "M"},
    {"usuario": "solicitante6", "municipio": "Zinacantepec", "predio": "Rancho El Mirador (prueba)",
     "centro": (19.2800, -99.7300),
     "curp": "DEMO000101HMCINC01", "clave_elector": "INCUMP00010115H100", "nacimiento": "2000-01-01", "sexo": "H"},
)


def _asegurar_catalogo() -> None:
    """Las personas incumplidas se cargan con la demostración; aquí se repite por si falta (no duplica)."""
    sesion = base_datos.nueva_sesion()
    try:
        demo._personas_incumplidas(sesion)
        sesion.commit()
    finally:
        sesion.close()


if __name__ == "__main__":
    _asegurar_catalogo()
    acompanantes.ACOMPANANTES = INCUMPLIDAS
    try:
        sys.exit(acompanantes.ejecutar(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(0)
