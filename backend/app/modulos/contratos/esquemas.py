from pydantic import BaseModel, Field


class ContratoEntrada(BaseModel):
    actividades: str = Field(default="", max_length=4000)


class ObservacionEntrada(BaseModel):
    observaciones: str = Field(default="", max_length=4000)


class ValidacionFirmaEntrada(BaseModel):
    aceptar: bool
    motivo: str = Field(default="", max_length=2000)
