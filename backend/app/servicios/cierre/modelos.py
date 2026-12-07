"""HU-26: cierre del ejercicio de una convocatoria."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class CierreConvocatoria(Base):
    __tablename__ = "cierres_convocatoria"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    publicacion_id: Mapped[int] = mapped_column(ForeignKey("publicaciones.id"), unique=True)
    resumen: Mapped[dict] = mapped_column(JSON, default=dict)
    cerrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    cerrado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
