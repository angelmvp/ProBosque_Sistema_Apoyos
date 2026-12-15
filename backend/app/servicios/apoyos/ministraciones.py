"""HU-22: cálculo del apoyo (Finanzas) y calendario de ministraciones por programa."""
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.nucleo.excepciones import Conflicto, NoEncontrado
from app.servicios import programas
from app.servicios.apoyos import calculo
from app.servicios.apoyos.modelos import CalculoApoyo, Ministracion
from app.servicios.autenticacion.modelos import Usuario
from app.servicios.bitacora.servicio import registrar
from app.servicios.cierre.guardia import exigir_abierta
from app.servicios.pagos.modelos import SolicitudPago
from app.servicios.solicitudes.modelos import Solicitud
from app.servicios.solicitudes.resumen import dinero, folio_de, nombre_de, obtener_solicitud

# Calendario de ministraciones (porcentaje, condición). Por confirmar con el área (PS y RHF son supuestos).
CC_UMBRAL_UNA_MINISTRACION_HA = Decimal("5")
CALENDARIO_UNICO = ((Decimal("100"), "verificacion"),)
CALENDARIO_70_30 = ((Decimal("70"), "firma_contrato"), (Decimal("30"), "verificacion"))
ETIQUETA_CONDICION = {"firma_contrato": "Al firmar el contrato", "verificacion": "Tras la verificación en campo"}


def etiqueta_condicion(programa_clave: str, condicion: str) -> str:
    """En MFS el segundo pago no espera una visita, sino la aceptación del entregable."""
    if programa_clave == programas.MFS and condicion == "verificacion":
        return "Al aceptar el entregable (bitácora o resolutivo)"
    return ETIQUETA_CONDICION[condicion]


def calendario(programa_clave: str, superficie_considerada: Decimal) -> tuple:
    """CC con 5 ha o menos: una del 100 % tras la verificación. Todo lo demás: 70/30."""
    if programa_clave == "capturando_carbono" and superficie_considerada <= CC_UMBRAL_UNA_MINISTRACION_HA:
        return CALENDARIO_UNICO
    return CALENDARIO_70_30


def repartir(monto_total: Decimal, calendario_programa: tuple) -> list[tuple[Decimal, Decimal, str]]:
    """`(porcentaje, monto, condición)` por ministración; la última absorbe el redondeo."""
    filas, acumulado = [], Decimal("0")
    for indice, (porcentaje, condicion) in enumerate(calendario_programa):
        if indice == len(calendario_programa) - 1:
            monto = monto_total - acumulado
        else:
            monto = calculo.redondear(monto_total * porcentaje / Decimal("100"))
        acumulado += monto
        filas.append((porcentaje, monto, condicion))
    return filas


def obtener(sesion: Session, solicitud_id: int) -> CalculoApoyo | None:
    return sesion.scalar(select(CalculoApoyo).where(CalculoApoyo.solicitud_id == solicitud_id))


def ministraciones_de(sesion: Session, calculo_id: int) -> list[Ministracion]:
    return list(sesion.scalars(select(Ministracion).where(Ministracion.calculo_id == calculo_id)
                               .order_by(Ministracion.numero)))


def _fijo(sesion: Session, calculo_apoyo: CalculoApoyo) -> bool:
    """El cálculo queda fijo con la primera solicitud de pago de cualquiera de sus ministraciones."""
    ids = [m.id for m in ministraciones_de(sesion, calculo_apoyo.id)]
    return bool(ids) and sesion.scalar(select(SolicitudPago.id).where(
        SolicitudPago.ministracion_id.in_(ids)).limit(1)) is not None


def _proyectar(sesion: Session, solicitud: Solicitud) -> tuple[Decimal, Decimal, bool, Decimal]:
    """`(monto, superficie_considerada, tope_aplicado, tarifa)` sin guardar nada."""
    exigir_abierta(sesion, solicitud)
    if solicitud.estado != "contratada":
        raise Conflicto("Solo se calcula el apoyo de una solicitud con contrato firmado (contratada).")
    proyeccion = calculo.proyectar(sesion, solicitud)
    if proyeccion is None:
        raise Conflicto({programas.SAH: "Falta la cuenca en el dictamen técnico.",
                         programas.MFS: "La solicitud no tiene modalidad de apoyo."}.get(
            solicitud.programa.clave, "La convocatoria no tiene tarifa por hectárea."))
    return proyeccion


def vista_previa(sesion: Session, solicitud_id: int) -> dict:
    """HU-22: el desglose y las ministraciones antes de «Confirmar cálculo» (no guarda nada)."""
    solicitud = obtener_solicitud(sesion, solicitud_id)
    monto, considerada, tope, _tarifa = _proyectar(sesion, solicitud)
    return {
        "solicitud_id": solicitud_id, "folio": folio_de(sesion, solicitud_id), "programa": solicitud.programa.nombre,
        "nombre": nombre_de(solicitud), "estado_solicitud": solicitud.estado,
        "superficie_considerada_ha": str(considerada.quantize(Decimal("0.0001"))), "tope_aplicado": tope,
        "monto_total": dinero(monto),
        "calculado_en": None, "fijo": False, "vista_previa": True,
        "ministraciones": [{"id": -numero, "numero": numero, "porcentaje": dinero(porcentaje), "monto": dinero(parte),
                            "condicion": condicion, "condicion_texto": etiqueta_condicion(solicitud.programa.clave, condicion),
                            "estado": "sin confirmar"}
                           for numero, (porcentaje, parte, condicion)
                           in enumerate(repartir(monto, calendario(solicitud.programa.clave, considerada)), start=1)],
    }


def calcular(sesion: Session, solicitud_id: int, usuario: Usuario) -> CalculoApoyo:
    """HU-22-CA-1 a CA-3. Recalculable hasta que exista una solicitud de pago."""
    solicitud = obtener_solicitud(sesion, solicitud_id)
    existente = obtener(sesion, solicitud_id)
    if existente is not None and _fijo(sesion, existente):
        raise Conflicto("El cálculo ya no se puede modificar: existe una solicitud de pago.")
    monto, considerada, tope, _tarifa = _proyectar(sesion, solicitud)
    if existente is None:
        existente = CalculoApoyo(solicitud_id=solicitud_id, superficie_considerada_ha=considerada,
                                 tope_aplicado=tope, monto_total=monto)
        sesion.add(existente)
    else:
        existente.superficie_considerada_ha, existente.tope_aplicado, existente.monto_total = considerada, tope, monto
    existente.calculado_por_id = usuario.id
    sesion.flush()
    # Al recalcular se conservan las filas (mismo número) para que sus ids no cambien.
    previas = {m.numero: m for m in ministraciones_de(sesion, existente.id)}
    nuevas = repartir(monto, calendario(solicitud.programa.clave, considerada))
    for numero, (porcentaje, parte, condicion) in enumerate(nuevas, start=1):
        fila = previas.pop(numero, None) or Ministracion(calculo_id=existente.id, numero=numero)
        fila.porcentaje, fila.monto, fila.condicion = porcentaje, parte, condicion
        sesion.add(fila)
    for sobrante in previas.values():
        sesion.delete(sobrante)
    sesion.flush()
    registrar(sesion, accion="apoyo_calculado", recurso=f"solicitud:{solicitud_id}", resultado="exitoso",
              detalle=f"{monto}", usuario_id=usuario.id)
    return existente


def a_dict(sesion: Session, solicitud_id: int) -> dict:
    calculo_apoyo = obtener(sesion, solicitud_id)
    if calculo_apoyo is None:
        raise NoEncontrado("La solicitud todavía no tiene cálculo de apoyo.")
    solicitud = obtener_solicitud(sesion, solicitud_id)
    return {
        "solicitud_id": solicitud_id, "folio": folio_de(sesion, solicitud_id), "programa": solicitud.programa.nombre,
        "nombre": nombre_de(solicitud), "estado_solicitud": solicitud.estado,
        "superficie_considerada_ha": str(calculo_apoyo.superficie_considerada_ha),
        "tope_aplicado": calculo_apoyo.tope_aplicado, "monto_total": dinero(calculo_apoyo.monto_total),
        "calculado_en": calculo_apoyo.calculado_en, "fijo": _fijo(sesion, calculo_apoyo), "vista_previa": False,
        "ministraciones": [{"id": m.id, "numero": m.numero, "porcentaje": dinero(m.porcentaje),
                            "monto": dinero(m.monto), "condicion": m.condicion,
                            "condicion_texto": etiqueta_condicion(solicitud.programa.clave, m.condicion), "estado": m.estado}
                           for m in ministraciones_de(sesion, calculo_apoyo.id)],
    }


def pendientes(sesion: Session) -> list[dict]:
    """Solicitudes contratadas que todavía no tienen cálculo de apoyo."""
    filas = []
    for solicitud in sesion.scalars(select(Solicitud).where(Solicitud.estado == "contratada").order_by(Solicitud.id)):
        if obtener(sesion, solicitud.id) is None:
            filas.append({"solicitud_id": solicitud.id, "folio": folio_de(sesion, solicitud.id),
                          "programa": solicitud.programa.nombre, "nombre": nombre_de(solicitud)})
    return filas
