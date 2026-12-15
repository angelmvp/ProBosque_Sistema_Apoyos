"""Estudio técnico por tercero de Restauración Hidrológico-Forestal (borrador sin mockup, 2026-12-14)."""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class EstudioTecnico(Base):
    __tablename__ = "estudios_tecnicos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), index=True)
    archivo_id: Mapped[int] = mapped_column(ForeignKey("archivos.id"))
    responsable: Mapped[str] = mapped_column(String(200))
    fecha_estudio: Mapped[date] = mapped_column(Date)
    resumen: Mapped[str] = mapped_column(Text, default="")
    estado: Mapped[str] = mapped_column(String(20), default="pendiente_direccion")
    # pendiente_direccion (la valida Dirección) -> pendiente (ya en el técnico) -> aprobado | observado
    observaciones_tecnico: Mapped[str] = mapped_column(Text, default="")
    subido_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    revisado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    revisado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
