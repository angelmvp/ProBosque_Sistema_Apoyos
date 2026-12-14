"""HU-23 y HU-24: solicitud de pago por ministración y registro del pago."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class SolicitudPago(Base):
    __tablename__ = "solicitudes_pago"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ministracion_id: Mapped[int] = mapped_column(ForeignKey("ministraciones.id", ondelete="CASCADE"), unique=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), index=True)
    estado: Mapped[str] = mapped_column(String(20), default="solicitada")  # solicitada | pagada | vencida
    solicitada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    solicitada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    fecha_limite_pago: Mapped[date] = mapped_column(Date)
    oficio_archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
    soporte: Mapped[str] = mapped_column(Text, default="")  # referencias al expediente, en texto


class Pago(Base):
    __tablename__ = "pagos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_pago_id: Mapped[int] = mapped_column(ForeignKey("solicitudes_pago.id", ondelete="CASCADE"),
                                                   unique=True)
    fecha: Mapped[date] = mapped_column(Date)
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    medio: Mapped[str] = mapped_column(String(20))  # cheque (entrega 1) | deposito (entrega 2)
    referencia: Mapped[str] = mapped_column(String(120), default="")
    con_retraso: Mapped[bool] = mapped_column(Boolean, default=False)
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    registrado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # La persona beneficiaria confirma en el portal que recibió el dinero (2026-12-13).
    recepcion_confirmada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    lote: Mapped[str] = mapped_column(String(40), default="")
