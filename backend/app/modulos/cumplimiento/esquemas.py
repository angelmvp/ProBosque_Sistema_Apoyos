from pydantic import BaseModel, Field


class VerificacionEntrada(BaseModel):
    porcentaje_cumplimiento: str = Field(default="", max_length=10)  # vacío: se usa el de la visita
    observaciones: str = Field(default="", max_length=4000)


class VisitaEntrada(BaseModel):
    porcentaje_cumplimiento: str = Field(max_length=10)
    observaciones: str = Field(default="", max_length=4000)


class ResolucionEntregable(BaseModel):
    aceptar: bool
    observaciones: str = Field(default="", max_length=4000)
