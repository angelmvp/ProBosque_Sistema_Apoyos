"""Integrantes del comité (HU-15). Son registros de demostración FICTICIOS.

En la operación real votan personas reales del Comité de Admisión y Seguimiento (R10); aquí la
Secretaría Técnica (`direccion.general`) captura sus votos. Idempotente.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.servicios.comite.modelos import IntegranteComite

NUMERO_INTEGRANTES = 5


def cargar(sesion: Session) -> None:
    existentes = {i.nombre for i in sesion.scalars(select(IntegranteComite))}
    for numero in range(1, NUMERO_INTEGRANTES + 1):
        nombre = f"Integrante de prueba {numero} (ficticio)"
        if nombre not in existentes:
            sesion.add(IntegranteComite(nombre=nombre, cargo="Vocal", activo=True, ficticio=True))
    sesion.flush()
