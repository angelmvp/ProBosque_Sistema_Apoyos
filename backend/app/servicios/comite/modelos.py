"""HU-15: integrantes, acta, votos y acuerdos del comité (integrantes ficticios en la demostración)."""
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class IntegranteComite(Base):
    __tablename__ = "integrantes_comite"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(String(200))
    cargo: Mapped[str] = mapped_column(String(120))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    ficticio: Mapped[bool] = mapped_column(Boolean, default=True)


class ActaComite(Base):
    __tablename__ = "actas_comite"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    priorizacion_id: Mapped[int] = mapped_column(ForeignKey("priorizaciones.id"), unique=True)
    numero_acuerdo: Mapped[str] = mapped_column(String(60), default="")
    fecha_sesion: Mapped[date | None] = mapped_column(Date, nullable=True)
    estado: Mapped[str] = mapped_column(String(20), default="borrador")  # borrador | emitida
    quorum_requerido: Mapped[int] = mapped_column(Integer, default=0)
    emitida_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    emitida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)


class VotoComite(Base):
    __tablename__ = "votos_comite"
    acta_id: Mapped[int] = mapped_column(ForeignKey("actas_comite.id", ondelete="CASCADE"), primary_key=True)
    integrante_id: Mapped[int] = mapped_column(ForeignKey("integrantes_comite.id"), primary_key=True)
    presente: Mapped[bool] = mapped_column(Boolean, default=False)
    voto: Mapped[str | None] = mapped_column(String(20), nullable=True)  # a_favor | en_contra | abstencion


class AcuerdoComite(Base):
    __tablename__ = "acuerdos_comite"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    acta_id: Mapped[int] = mapped_column(ForeignKey("actas_comite.id", ondelete="CASCADE"), index=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id"))
    decision: Mapped[str] = mapped_column(String(20))  # aprobada | lista_espera | no_aprobada
    motivo: Mapped[str] = mapped_column(Text, default="")
    modifica_propuesta: Mapped[bool] = mapped_column(Boolean, default=False)
    orden_lista_espera: Mapped[int | None] = mapped_column(Integer, nullable=True)
    monto_aprobado: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
