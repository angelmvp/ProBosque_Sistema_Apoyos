"""Entidades persistentes de solicitudes, recepción, folios y acuses."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.nucleo.base_datos import Base


class Solicitud(Base):
    __tablename__ = "solicitudes"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitante_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    programa_id: Mapped[int] = mapped_column(ForeignKey("programas.id"))
    municipio_id: Mapped[int] = mapped_column(ForeignKey("municipios.id"))
    region_id: Mapped[int] = mapped_column(ForeignKey("regiones.id"))
    estado: Mapped[str] = mapped_column(String(30), default="borrador")
    datos_501: Mapped[dict] = mapped_column(JSON, default=dict)
    datos_502: Mapped[dict] = mapped_column(JSON, default=dict)
    aviso_privacidad: Mapped[bool] = mapped_column(default=False)
    # Se asigna al crear el borrador (PRE-CC2026-01); el folio definitivo, al recibir.
    prefolio: Mapped[str | None] = mapped_column(String(40), unique=True, nullable=True)
    # Convocatoria (publicación) a la que aplica la solicitud.
    publicacion_id: Mapped[int | None] = mapped_column(ForeignKey("publicaciones.id"), nullable=True)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    actualizada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                       onupdate=func.now())
    enviada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    recibida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Se fija al recibir (HU-07) con apoyos.calculo; nulo si la convocatoria no tiene tarifa.
    monto_solicitado: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    solicitante = relationship("Usuario", lazy="joined")
    programa = relationship("Programa", lazy="joined")
    municipio = relationship("Municipio", lazy="joined")
    region = relationship("Region", lazy="joined")


class Recepcion(Base):
    __tablename__ = "recepciones"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    receptor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    observacion: Mapped[str] = mapped_column(Text, default="")
    recibida_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Folio(Base):
    __tablename__ = "folios"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    programa_id: Mapped[int | None] = mapped_column(ForeignKey("programas.id"), nullable=True)
    anio: Mapped[int] = mapped_column(Integer)
    consecutivo: Mapped[int] = mapped_column(Integer)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id"), unique=True)
    valor: Mapped[str] = mapped_column(String(40), unique=True)
    __table_args__ = (UniqueConstraint("programa_id", "anio", "consecutivo",
                                       name="uq_folio_programa_anio_consecutivo"),)


class ContadorFolio(Base):
    __tablename__ = "contadores_folio"
    programa_id: Mapped[int] = mapped_column(ForeignKey("programas.id"), primary_key=True)
    anio: Mapped[int] = mapped_column(Integer, primary_key=True)
    tipo: Mapped[str] = mapped_column(String(10), primary_key=True)  # "pre" | "folio"
    consecutivo: Mapped[int] = mapped_column(Integer, nullable=False, default=0)


class Acuse(Base):
    __tablename__ = "acuses"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id"))
    tipo: Mapped[str] = mapped_column(String(20), default="recepcion")  # "envio" | "recepcion"
    archivo_id: Mapped[int] = mapped_column(ForeignKey("archivos.id"))
    __table_args__ = (UniqueConstraint("solicitud_id", "tipo", name="uq_acuse_solicitud_tipo"),)
    generado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RegistroRefrendo(Base):
    """Registro previo de apoyo (años anteriores) contra el que se valida el folio de refrendo. Datos ficticios."""
    __tablename__ = "registros_refrendo"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    anio: Mapped[int] = mapped_column(Integer)
    folio: Mapped[str] = mapped_column(String(40))
    curp: Mapped[str] = mapped_column(String(18))
    nombre: Mapped[str] = mapped_column(String(200))
    programa_clave: Mapped[str] = mapped_column(String(60))
    predio: Mapped[str] = mapped_column(String(200), default="")
    superficie_ha: Mapped[Decimal | None] = mapped_column(Numeric(10, 3), nullable=True)
    municipio: Mapped[str] = mapped_column(String(120), default="")
    __table_args__ = (UniqueConstraint("anio", "folio", name="uq_registro_refrendo_anio_folio"),)
