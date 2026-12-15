"""HU-35: sustitución de una baja con la primera candidata viable de la lista de espera."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, Numeric, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class Sustitucion(Base):
    __tablename__ = "sustituciones"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    baja_solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id"), index=True)  # una baja puede tener varias
    sustituta_solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id"), unique=True)
    monto_liberado: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    monto_aprobado: Mapped[Decimal] = mapped_column(Numeric(14, 2))  # monto con el que la sustituta entra a contrato
    motivo: Mapped[str] = mapped_column(Text, default="")
    omitidas: Mapped[list] = mapped_column(JSON, default=list)  # candidatas anteriores y por qué se omitieron
    aplicada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    aplicada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
