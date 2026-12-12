"""HU-25: incidencias de incumplimiento (suspensión o baja) con evidencia."""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class Incidencia(Base):
    __tablename__ = "incidencias"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), index=True)
    causa: Mapped[str] = mapped_column(String(40))
    fecha_deteccion: Mapped[date] = mapped_column(Date)
    descripcion: Mapped[str] = mapped_column(Text)
    accion: Mapped[str] = mapped_column(String(20))  # suspension | baja
    estado: Mapped[str] = mapped_column(String(20), default="vigente")  # vigente | levantada
    estado_previo: Mapped[str] = mapped_column(String(30))  # estado de la solicitud antes de la incidencia
    evidencias: Mapped[list] = mapped_column(JSON, default=list)  # ids de archivo
    registrada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    registrada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    motivo_levantamiento: Mapped[str] = mapped_column(Text, default="")
    levantada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    levantada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
