"""HU-13 y HU-14: puntaje, propuesta de priorización y lista de espera."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class Puntaje(Base):
    __tablename__ = "puntajes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    total: Mapped[int] = mapped_column(Integer)
    detalle: Mapped[list] = mapped_column(JSON, default=list)  # criterio, puntos, máximo y dato de origen
    calculado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    calculado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    congelado: Mapped[bool] = mapped_column(Boolean, default=False)


class Priorizacion(Base):
    __tablename__ = "priorizaciones"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    publicacion_id: Mapped[int] = mapped_column(ForeignKey("publicaciones.id"), unique=True)
    estado: Mapped[str] = mapped_column(String(20), default="propuesta")  # propuesta | enviada_comite | cerrada
    presupuesto_total: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    # Monto autorizado por el comité para el corte (2026-12-13). Vacío = el presupuesto publicado. Puede ser mayor.
    monto_autorizado: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    monto_autorizado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    monto_autorizado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    generada_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    generada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    enviada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class PriorizacionItem(Base):
    __tablename__ = "priorizacion_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    priorizacion_id: Mapped[int] = mapped_column(ForeignKey("priorizaciones.id", ondelete="CASCADE"),
                                                 index=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id"))
    posicion: Mapped[int] = mapped_column(Integer)
    puntaje: Mapped[int] = mapped_column(Integer)
    monto: Mapped[Decimal] = mapped_column(Numeric(14, 2))
    resultado_propuesto: Mapped[str] = mapped_column(String(20))  # asignada | lista_espera
    motivo: Mapped[str] = mapped_column(String(30), default="")  # presupuesto_insuficiente | ""
    orden_lista_espera: Mapped[int | None] = mapped_column(Integer, nullable=True)
    presupuesto_restante: Mapped[Decimal] = mapped_column(Numeric(14, 2))
