from pydantic import BaseModel, Field


class LevantamientoEntrada(BaseModel):
    motivo: str = Field(default="", max_length=2000)
