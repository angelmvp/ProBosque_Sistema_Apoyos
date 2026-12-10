"""Seguimiento posterior a la recepción: faltantes y plazo (HU-08), visitas (HU-09),
polígonos (HU-10), su validación por la Delegación (HU-10.5) y dictamen técnico (HU-11)."""
from datetime import date, datetime

from sqlalchemy import (
    Boolean, Date, DateTime, Float, ForeignKey, Integer, JSON, String, Text, false, func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class DiaInhabil(Base):
    """Calendario de días inhábiles para calcular días hábiles (por confirmar con el área)."""
    __tablename__ = "dias_inhabiles"
    fecha: Mapped[date] = mapped_column(Date, primary_key=True)
    descripcion: Mapped[str] = mapped_column(String(160), default="")


class Requerimiento(Base):
    """Documentos faltantes notificados a la persona solicitante, con fecha límite."""
    __tablename__ = "requerimientos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), index=True)
    faltantes: Mapped[list] = mapped_column(JSON, default=list)
    mensaje: Mapped[str] = mapped_column(Text, default="")
    plazo_dias_habiles: Mapped[int] = mapped_column(Integer)
    fecha_limite: Mapped[date] = mapped_column(Date)
    estado: Mapped[str] = mapped_column(String(20), default="abierto")  # abierto|cumplido|vencido
    creado_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    cerrado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Notificacion(Base):
    """Bandeja de salida de correos. Si no hay SMTP configurado queda registrada sin enviarse."""
    __tablename__ = "notificaciones"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int | None] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"),
                                                     nullable=True, index=True)
    destinatario: Mapped[str] = mapped_column(String(255))
    tipo: Mapped[str] = mapped_column(String(40))
    asunto: Mapped[str] = mapped_column(String(255))
    cuerpo: Mapped[str] = mapped_column(Text)
    enviada: Mapped[bool] = mapped_column(Boolean, default=False)
    error: Mapped[str] = mapped_column(Text, default="")
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Visita(Base):
    __tablename__ = "visitas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), index=True)
    fecha_programada: Mapped[date] = mapped_column(Date)
    tecnico_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    programada_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    # programada | realizada | no_realizada
    estado: Mapped[str] = mapped_column(String(20), default="programada")
    causa_no_realizada: Mapped[str] = mapped_column(Text, default="")
    diagnostico: Mapped[dict] = mapped_column(JSON, default=dict)
    evidencias: Mapped[list] = mapped_column(JSON, default=list)  # ids de archivos
    cerrada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cerrada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    creada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Poligono(Base):
    __tablename__ = "poligonos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    vertices: Mapped[list] = mapped_column(JSON, default=list)  # [{"lat":..,"lon":..}]
    superficie_calculada_ha: Mapped[float] = mapped_column(Float)
    superficie_declarada_ha: Mapped[float | None] = mapped_column(Float, nullable=True)
    diferencia_porcentaje: Mapped[float | None] = mapped_column(Float, nullable=True)
    elegible: Mapped[bool] = mapped_column(Boolean, default=True)
    motivo: Mapped[str] = mapped_column(Text, default="")
    capturado_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    capturado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                    onupdate=func.now())
    # HU-10.5: validación de la Delegación Regional (pendiente | validado | devuelto).
    validacion: Mapped[str] = mapped_column(String(20), default="pendiente", server_default="pendiente")
    zona_correcta: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    trazo_correcto: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    observaciones_validacion: Mapped[str] = mapped_column(Text, default="", server_default="")
    validado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    validado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DictamenTecnico(Base):
    __tablename__ = "dictamenes_tecnicos"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    solicitud_id: Mapped[int] = mapped_column(ForeignKey("solicitudes.id", ondelete="CASCADE"), unique=True)
    criterios: Mapped[dict] = mapped_column(JSON, default=dict)
    resultado: Mapped[str] = mapped_column(String(20), default="")  # procede | no_procede
    fundamento: Mapped[str] = mapped_column(Text, default="")
    observaciones: Mapped[str] = mapped_column(Text, default="")
    restriccion: Mapped[str] = mapped_column(Text, default="")
    estado: Mapped[str] = mapped_column(String(20), default="borrador")  # borrador | emitido
    elaborado_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    emitido_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)
    actualizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(),
                                                      onupdate=func.now())
