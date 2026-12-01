from pydantic import BaseModel


class RevisionDocumentoEntrada(BaseModel):
    resultado: str  # "cumple" | "no_cumple"
    observacion: str = ""


class RecepcionEntrada(BaseModel):
    observacion: str = ""
