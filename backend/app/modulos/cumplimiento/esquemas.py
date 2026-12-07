from pydantic import BaseModel, Field


class VerificacionEntrada(BaseModel):
    porcentaje_cumplimiento: str = Field(max_length=10)
    observaciones: str = Field(default="", max_length=4000)
