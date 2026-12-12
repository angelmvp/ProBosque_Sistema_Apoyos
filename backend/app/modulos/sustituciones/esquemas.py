from pydantic import BaseModel, Field


class SustitucionEntrada(BaseModel):
    candidata_id: int | None = None
    motivo: str = Field(default="", max_length=2000)
