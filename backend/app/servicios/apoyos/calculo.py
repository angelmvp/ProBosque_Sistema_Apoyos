"""Cálculo del monto de apoyo. Lo comparten HU-07/HU-14 (`monto_solicitado`) y HU-22."""
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import DatosInvalidos
from app.servicios.publicacion.modelos import Publicacion
from app.servicios.requisitos.modelos import ConceptoSuperficie, SuperficieSolicitud
from app.servicios.requisitos.servicio import CONCEPTOS_CON_ANIO
from app.servicios.solicitudes.modelos import Solicitud

# Topes de superficie por solicitud, en hectáreas. CC y PS: según las RO. RHF: ficticio, por confirmar.
TOPES_HA = {
    "capturando_carbono": Decimal("200"),
    "plantaciones_sustentables": Decimal("150"),
    "restauracion_hidrologico_forestal": Decimal("50"),
}
CENTAVOS = Decimal("0.01")


def _decimal(valor) -> Decimal:
    return valor if isinstance(valor, Decimal) else Decimal(str(valor))


def redondear(valor: Decimal) -> Decimal:
    return valor.quantize(CENTAVOS, rounding=ROUND_HALF_UP)


def calcular_monto(superficie_ha, programa_clave: str,
                   tarifa_por_ha) -> tuple[Decimal, Decimal, bool]:
    """Devuelve `(monto, superficie_considerada, tope_aplicado)`. Si la superficie supera el tope
    del programa se usa el tope. Sin tope definido para el programa, no se limita."""
    superficie, tarifa = _decimal(superficie_ha), _decimal(tarifa_por_ha)
    if superficie < 0 or tarifa < 0:
        raise DatosInvalidos("La superficie y la tarifa no pueden ser negativas.")
    tope = TOPES_HA.get(programa_clave)
    tope_aplicado = tope is not None and superficie > tope
    considerada = tope if tope_aplicado else superficie
    return redondear(considerada * tarifa), considerada, tope_aplicado


def superficie_apoyable(sesion: Session, solicitud: Solicitud) -> Decimal:
    """Hectáreas nuevas de la solicitud. Los conceptos de preservación (RHF) y mantenimiento (PS) de
    los tres años previos son antecedentes, no superficie nueva, y no se suman."""
    filas = sesion.execute(
        select(ConceptoSuperficie.clave, SuperficieSolicitud.hectareas)
        .join(SuperficieSolicitud, SuperficieSolicitud.concepto_id == ConceptoSuperficie.id)
        .where(SuperficieSolicitud.solicitud_id == solicitud.id))
    return sum((_decimal(ha) for clave, ha in filas if clave not in CONCEPTOS_CON_ANIO), Decimal("0"))


def monto_para_solicitud(sesion: Session, solicitud: Solicitud) -> Decimal | None:
    """Monto con la tarifa de la convocatoria; `None` si la convocatoria no tiene tarifa."""
    convocatoria = sesion.get(Publicacion, solicitud.publicacion_id) if solicitud.publicacion_id else None
    if convocatoria is None or convocatoria.tarifa_por_ha is None:
        return None
    return calcular_monto(superficie_apoyable(sesion, solicitud), solicitud.programa.clave,
                          convocatoria.tarifa_por_ha)[0]
