"""Cálculo de días hábiles (sin sábados, domingos ni días del calendario de inhábiles)."""
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.servicios.seguimiento.modelos import DiaInhabil


def inhabiles(sesion: Session) -> set[date]:
    return set(sesion.scalars(select(DiaInhabil.fecha)))


def es_habil(dia: date, no_habiles: set[date]) -> bool:
    return dia.weekday() < 5 and dia not in no_habiles


def sumar_dias_habiles(inicio: date, dias: int, no_habiles: set[date]) -> date:
    """El día de inicio no cuenta: el día 1 es el siguiente día hábil."""
    actual, restantes = inicio, dias
    while restantes > 0:
        actual += timedelta(days=1)
        if es_habil(actual, no_habiles):
            restantes -= 1
    return actual


def dias_habiles_restantes(hoy: date, limite: date, no_habiles: set[date]) -> int:
    """Días hábiles que faltan después de hoy hasta la fecha límite (inclusive). Negativo si ya pasó."""
    if hoy > limite:
        return -sum(1 for n in range((hoy - limite).days)
                    if es_habil(limite + timedelta(days=n + 1), no_habiles))
    return sum(1 for n in range((limite - hoy).days) if es_habil(hoy + timedelta(days=n + 1), no_habiles))
