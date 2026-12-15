"""HU-20 y HU-21: informe final (solo CC) y verificación en campo con minuta."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, Numeric, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class InformeFinal(Base):
    __tablename__ = "informes_finales"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    archivo_id: Mapped[int] = mapped_column(ForeignKey("archivos.id"))
    evidencias: Mapped[list] = mapped_column(JSON, default=list)  # ids de archivo
    entregado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    extemporaneo: Mapped[bool] = mapped_column(Boolean, default=False)


class VerificacionCumplimiento(Base):
    __tablename__ = "verificaciones_cumplimiento"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), index=True)
    porcentaje_cumplimiento: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    minimo_requerido: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    observaciones: Mapped[str] = mapped_column(Text, default="")
    evidencias: Mapped[list] = mapped_column(JSON, default=list)
    cumple: Mapped[bool] = mapped_column(Boolean)
    minuta_archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
    pago_solicitado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verificada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    verificada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class VisitaCumplimiento(Base):
    """Etapa 1 de HU-21 (2026-12-13): el técnico de campo visita el predio y captura el reporte y la evidencia.
    No cambia el estado de la solicitud; la Delegación la consulta y emite su resolución (etapa 2)."""
    __tablename__ = "visitas_cumplimiento"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), index=True)
    porcentaje_cumplimiento: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    observaciones: Mapped[str] = mapped_column(Text, default="")
    evidencias: Mapped[list] = mapped_column(JSON, default=list)  # ids de archivo
    acuse_archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
    tecnico_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    visitada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
