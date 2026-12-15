from pydantic import BaseModel, Field


class ContratoEntrada(BaseModel):
    actividades: list[str] = Field(default_factory=list, max_length=60)  # claves de la lista
    otras: str = Field(default="", max_length=1000)  # escritas a mano, una por renglón


class ObservacionEntrada(BaseModel):
    observaciones: str = Field(default="", max_length=4000)


class ValidacionFirmaEntrada(BaseModel):
    aceptar: bool
    motivo: str = Field(default="", max_length=2000)
