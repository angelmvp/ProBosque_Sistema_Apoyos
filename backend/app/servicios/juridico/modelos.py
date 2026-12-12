"""HU-12: catálogo de personas incumplidas (datos ficticios) y dictamen jurídico."""
from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class PersonaIncumplida(Base):
    """Personas con adeudo o incumplimiento con PROBOSQUE. HU-36 lo mantendrá después."""
    __tablename__ = "personas_incumplidas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    identificador: Mapped[str] = mapped_column(String(20), index=True)  # CURP o RFC
    nombre: Mapped[str] = mapped_column(String(200))
    tipo: Mapped[str] = mapped_column(String(20))  # incumplimiento | adeudo
    motivo: Mapped[str] = mapped_column(Text, default="")
    vigente: Mapped[bool] = mapped_column(Boolean, default=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DictamenJuridico(Base):
    __tablename__ = "dictamenes_juridicos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    estado: Mapped[str] = mapped_column(String(20), default="borrador")  # borrador | emitido
    resultado: Mapped[str] = mapped_column(String(20), default="")  # procedente | no_procedente
    motivo: Mapped[str] = mapped_column(Text, default="")
    en_listado_incumplidos: Mapped[bool] = mapped_column(Boolean, default=False)
    tiene_adeudo: Mapped[bool] = mapped_column(Boolean, default=False)
    litigio_predio: Mapped[bool] = mapped_column(Boolean, default=False)
    documentos_sin_validez: Mapped[bool] = mapped_column(Boolean, default=False)
    sancion_profepa: Mapped[bool] = mapped_column(Boolean, default=False)
    # Acreditaciones del mockup HU12 (pedido del equipo): todas las que aplican deben estar para «procedente».
    acredita_propiedad: Mapped[bool] = mapped_column(Boolean, default=False)
    identidad_coincide: Mapped[bool] = mapped_column(Boolean, default=False)
    representacion_acreditada: Mapped[bool] = mapped_column(Boolean, default=False)
    sin_controversia: Mapped[bool] = mapped_column(Boolean, default=False)
    observaciones: Mapped[str] = mapped_column(Text, default="")
    elaborado_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    emitido_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                      onupdate=func.now())
