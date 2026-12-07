from pydantic import BaseModel


class PublicarEntrada(BaseModel):
    listados: list[str] | None = None  # None = los tres listados
