"""Completa los acuerdos del comité de las solicitudes RHF «aprobadas» que no tienen monto (dato ficticio).

    docker compose exec backend python -m app.semillas.rhf_acuerdos_demo

Algunas solicitudes RHF de la demo quedaron en estado «aprobada» sin acuerdo en el acta emitida, y el contrato
(HU-17) no se puede elaborar sin él. Este script les agrega un acuerdo «aprobada» con monto en el acta emitida de RHF,
para que el flujo siga: contrato (con la obligación de cumplir el anexo PTRFI) → firma → estudio técnico.
No toca las que ya tienen acuerdo ni las sustitutas.
"""
from decimal import Decimal

from sqlalchemy import select

import app.modelos  # noqa: F401  (registra todos los modelos)
from app.nucleo import base_datos
from app.servicios.comite.modelos import ActaComite, AcuerdoComite
from app.servicios.contratos.servicio import acuerdo_aprobado
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.sustituciones.modelos import Sustitucion

RHF = "restauracion_hidrologico_forestal"
MONTO_DEMO = Decimal("50000.00")


def _acta_rhf(sesion) -> ActaComite | None:
    """El acta emitida más reciente que ya tenga alguna solicitud de RHF."""
    for acta in sesion.scalars(select(ActaComite).where(ActaComite.estado == "emitida").order_by(ActaComite.id.desc())):
        for acuerdo in sesion.scalars(select(AcuerdoComite).where(AcuerdoComite.acta_id == acta.id)):
            s = sesion.get(Solicitud, acuerdo.solicitud_id)
            if s is not None and s.programa.clave == RHF:
                return acta
    return None


def ejecutar() -> None:
    sesion = base_datos.nueva_sesion()
    try:
        acta = _acta_rhf(sesion)
        if acta is None:
            print("No hay acta emitida de RHF; corre primero el flujo del comité.")
            return
        creados = []
        for s in sesion.scalars(select(Solicitud).where(Solicitud.estado == "aprobada").order_by(Solicitud.id)):
            if s.programa.clave != RHF or acuerdo_aprobado(sesion, s.id) is not None:
                continue
            if sesion.scalar(select(Sustitucion).where(Sustitucion.sustituta_solicitud_id == s.id)) is not None:
                continue
            # Si ya figuraba en el acta con otra decisión, se corrige ese acuerdo en lugar de duplicarlo.
            acuerdo = sesion.scalar(select(AcuerdoComite).where(
                AcuerdoComite.acta_id == acta.id, AcuerdoComite.solicitud_id == s.id))
            if acuerdo is None:
                acuerdo = AcuerdoComite(acta_id=acta.id, solicitud_id=s.id)
                sesion.add(acuerdo)
            acuerdo.decision = "aprobada"
            acuerdo.monto_aprobado = MONTO_DEMO
            acuerdo.motivo = "Dato de prueba: aprobada para continuar el flujo de RHF."
            creados.append(s.id)
        sesion.commit()
    finally:
        sesion.close()
    print(f"Acuerdos con monto agregados a las solicitudes: {creados}." if creados else
          "Todas las solicitudes RHF aprobadas ya tienen acuerdo con monto.")


if __name__ == "__main__":
    ejecutar()
