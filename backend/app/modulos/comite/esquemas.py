from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class AcuerdoEntrada(BaseModel):
    solicitud_id: int
    decision: str
    motivo: str = Field(default="", max_length=2000)


class AcuerdosEntrada(BaseModel):
    fecha_sesion: date | None = None
    acuerdos: list[AcuerdoEntrada] = Field(default_factory=list)


class CorteEntrada(BaseModel):
    monto_autorizado: Decimal


class VotoEntrada(BaseModel):
    integrante_id: int
    presente: bool = False
    voto: str | None = None


class VotosEntrada(BaseModel):
    votos: list[VotoEntrada] = Field(default_factory=list)
