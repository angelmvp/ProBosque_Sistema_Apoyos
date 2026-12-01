"""Expedientes (base de SRV-03). Nacen al recibir una solicitud y conservan el mismo folio."""
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.nucleo.base_datos import Base
from app.servicios.catalogo.modelos import Programa, Region


class Expediente(Base):
    __tablename__ = "expedientes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    folio: Mapped[str] = mapped_column(String(40), unique=True)
    programa_id: Mapped[int] = mapped_column(ForeignKey("programas.id"))
    region_id: Mapped[int] = mapped_column(ForeignKey("regiones.id"))
    tramite: Mapped[str] = mapped_column(String(160))
    solicitud_id: Mapped[int | None] = mapped_column(ForeignKey("solicitudes.id"), unique=True,
                                                     nullable=True)
    publicacion_id: Mapped[int | None] = mapped_column(ForeignKey("publicaciones.id"), nullable=True)
    estado: Mapped[str] = mapped_column(String(30), default="abierto")
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    programa: Mapped[Programa] = relationship(lazy="joined")
    region: Mapped[Region] = relationship(lazy="joined")
    documentos: Mapped[list["ExpedienteDocumento"]] = relationship(
        lazy="selectin", order_by="ExpedienteDocumento.id", cascade="all, delete-orphan")


class ExpedienteDocumento(Base):
    """Documentos del expediente: los presentados por la persona y los generados por el sistema
    (acuses ahora; dictámenes y oficios en sprints siguientes)."""
    __tablename__ = "expediente_documentos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    expediente_id: Mapped[int] = mapped_column(ForeignKey("expedientes.id", ondelete="CASCADE"))
    archivo_id: Mapped[int] = mapped_column(ForeignKey("archivos.id"))
    origen: Mapped[str] = mapped_column(String(20))  # "presentado" | "generado"
    tipo: Mapped[str] = mapped_column(String(60))
    etiqueta: Mapped[str] = mapped_column(String(255))
    agregado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (UniqueConstraint("expediente_id", "archivo_id", name="uq_expediente_archivo"),)
