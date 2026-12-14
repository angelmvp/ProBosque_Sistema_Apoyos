"""Integrantes del comité (HU-15): cinco vocales y la Dirección General. Idempotente.

Los nombres de las vocalías los asignó el equipo para la demostración (2026-12-14); cuando PROBOSQUE dé los de su
Comité de Admisión y Seguimiento, se cambian aquí. La Secretaría Técnica (`direccion.general`) captura los votos.
"""
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.servicios.comite.modelos import IntegranteComite

INTEGRANTES = (
    ("María Fernanda López Hernández", "Vocal"),
    ("José Luis Ramírez Cruz", "Vocal"),
    ("Ana Patricia Gómez Sánchez", "Vocal"),
    ("Carlos Alberto Mendoza Rivera", "Vocal"),
    ("Laura Elena Torres García", "Vocal"),
    ("Gabriela", "Dirección General"),
)


def cargar(sesion: Session) -> None:
    existentes = {i.nombre: i for i in sesion.scalars(select(IntegranteComite))}
    for numero, (nombre, cargo) in enumerate(INTEGRANTES, start=1):
        if nombre in existentes:
            continue
        # Las bases anteriores tienen «Integrante de prueba N (ficticio)»: se renombra para conservar sus votos.
        anterior = existentes.get(f"Integrante de prueba {numero} (ficticio)")
        if anterior is None:
            sesion.add(IntegranteComite(nombre=nombre, cargo=cargo, activo=True, ficticio=False))
        else:
            anterior.nombre, anterior.cargo, anterior.ficticio = nombre, cargo, False
    sesion.flush()
