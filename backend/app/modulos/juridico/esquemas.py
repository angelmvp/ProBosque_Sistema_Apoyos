from pydantic import BaseModel, Field


class DictamenJuridicoEntrada(BaseModel):
    resultado: str = ""
    motivo: str = Field(default="", max_length=3000)
    en_listado_incumplidos: bool = False
    tiene_adeudo: bool = False
    litigio_predio: bool = False
    documentos_sin_validez: bool = False
    sancion_profepa: bool = False
    observaciones: str = Field(default="", max_length=3000)
