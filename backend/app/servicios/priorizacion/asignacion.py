"""HU-14: asignación por orden de puntaje con corte por cupos y por presupuesto (6.3 del plan).

Función pura, sin base de datos: recibe las candidatas y devuelve una fila por candidata.
"""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

MOTIVO_CUPO = "cupo_agotado"
MOTIVO_PRESUPUESTO = "presupuesto_insuficiente"


@dataclass(frozen=True)
class Candidata:
    solicitud_id: int
    puntaje: int
    recibida_en: datetime
    folio: str
    monto: Decimal


@dataclass(frozen=True)
class Fila:
    solicitud_id: int
    posicion: int
    puntaje: int
    monto: Decimal
    resultado: str  # asignada | lista_espera
    motivo: str  # cupo_agotado | presupuesto_insuficiente | ""
    orden_lista_espera: int | None
    presupuesto_restante: Decimal  # después de esta fila


def ordenar(candidatas: list[Candidata]) -> list[Candidata]:
    """D4: puntaje descendente; empate por fecha de registro ascendente; después por folio."""
    return sorted(candidatas, key=lambda c: (-c.puntaje, c.recibida_en, c.folio))


def asignar(candidatas: list[Candidata], cupos_maximos: int, presupuesto_total: Decimal) -> list[Fila]:
    """Lo que no cabe por cupo o por presupuesto pasa a lista de espera y se sigue con la siguiente."""
    cupos, restante, espera = cupos_maximos, presupuesto_total, 0
    filas = []
    for posicion, c in enumerate(ordenar(candidatas), 1):
        motivo, orden = "", None
        if cupos <= 0:
            resultado, motivo = "lista_espera", MOTIVO_CUPO
        elif c.monto > restante:
            resultado, motivo = "lista_espera", MOTIVO_PRESUPUESTO
        else:
            resultado = "asignada"
            cupos -= 1
            restante -= c.monto
        if resultado == "lista_espera":
            espera += 1
            orden = espera
        filas.append(Fila(c.solicitud_id, posicion, c.puntaje, c.monto, resultado, motivo, orden, restante))
    return filas
