"""HU-22: cálculo del apoyo y calendario de ministraciones."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class CalculoApoyo(Base):
    __tablename__ = "calculos_apoyo"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    superficie_considerada_ha: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    tope_aplicado: Mapped[bool] = mapped_column(Boolean, default=False)
    monto_total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    calculado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    calculado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Ministracion(Base):
    __tablename__ = "ministraciones"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calculo_id: Mapped[int] = mapped_column(ForeignKey("calculos_apoyo.id", ondelete="CASCADE"), index=True)
    numero: Mapped[int] = mapped_column(Integer)
    porcentaje: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    condicion: Mapped[str] = mapped_column(String(20))  # firma_contrato | verificacion
    estado: Mapped[str] = mapped_column(String(20), default="programada")  # programada | solicitada | pagada
