"""HU-17 y HU-18: contrato de apoyo, revisión jurídica y firma autógrafa digitalizada."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base

ESTADOS_CONTRATO = ("borrador", "en_revision", "observado", "liberado", "firma_cargada", "firmado", "vencido")


class Contrato(Base):
    __tablename__ = "contratos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    tipo: Mapped[str] = mapped_column(String(20), default="contrato")  # contrato | convenio | adenda
    estado: Mapped[str] = mapped_column(String(20), default="borrador")
    superficie_ha: Mapped[Decimal] = mapped_column(Numeric(12, 4), default=0)
    actividades: Mapped[str] = mapped_column(Text, default="")
    monto_total: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=0)
    observaciones_juridico: Mapped[str] = mapped_column(Text, default="")
    elaborado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    liberado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fecha_limite_firma: Mapped[date | None] = mapped_column(Date, nullable=True)
    archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
    archivo_firmado_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
    motivo_rechazo_firma: Mapped[str] = mapped_column(Text, default="")
    # Firma con el botón «Firmar» (2026-12-13): el sistema pone el nombre de la cuenta y la fecha y hora en el PDF.
    firma_aplicada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    firmado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    fecha_fin: Mapped[date | None] = mapped_column(Date, nullable=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CuentaBancaria(Base):
    """HU-19: datos bancarios de la persona beneficiaria (la CLABE solo se muestra enmascarada)."""
    __tablename__ = "cuentas_bancarias"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    titular: Mapped[str] = mapped_column(String(200))
    banco: Mapped[str] = mapped_column(String(120))
    clabe: Mapped[str] = mapped_column(String(18))
    caratula_archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
    registrada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
