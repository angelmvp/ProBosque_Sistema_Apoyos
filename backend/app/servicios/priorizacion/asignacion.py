"""HU-14: asignación por orden de puntaje con corte ÚNICAMENTE por presupuesto (sin máximo de cupos).

Función pura, sin base de datos: recibe las candidatas y el monto disponible y devuelve una fila por candidata.
El corte lo determina el dinero: se asigna de mayor a menor puntaje (desempate por fecha de registro) y lo que no
cabe en lo que queda pasa a lista de espera; se sigue con la siguiente, que quizá sí cabe.
"""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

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
    motivo: str  # presupuesto_insuficiente | ""
    orden_lista_espera: int | None
    presupuesto_restante: Decimal  # después de esta fila


def ordenar(candidatas: list[Candidata]) -> list[Candidata]:
    """D4: puntaje descendente; empate por fecha de registro ascendente; después por folio."""
    return sorted(candidatas, key=lambda c: (-c.puntaje, c.recibida_en, c.folio))


def asignar(candidatas: list[Candidata], monto_disponible: Decimal) -> list[Fila]:
    """Lo que no cabe en el monto disponible pasa a lista de espera y se sigue con la siguiente."""
    restante, espera = Decimal(monto_disponible), 0
    filas = []
    for posicion, c in enumerate(ordenar(candidatas), 1):
        motivo, orden = "", None
        if c.monto > restante:
            resultado, motivo = "lista_espera", MOTIVO_PRESUPUESTO
        else:
            resultado = "asignada"
            restante -= c.monto
        if resultado == "lista_espera":
            espera += 1
            orden = espera
        filas.append(Fila(c.solicitud_id, posicion, c.puntaje, c.monto, resultado, motivo, orden, restante))
    return filas
