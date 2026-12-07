from datetime import date

from pydantic import BaseModel, Field


class PagoEntrada(BaseModel):
    fecha: date | None = None
    monto: str = Field(default="", max_length=20)
    medio: str = Field(default="cheque", max_length=20)
    referencia: str = Field(default="", max_length=120)
