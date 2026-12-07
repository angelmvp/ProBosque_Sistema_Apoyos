"""HU-16: resultados publicados. `resultados_items` no guarda nunca el nombre completo."""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.nucleo.base_datos import Base


class ResultadoPublicado(Base):
    __tablename__ = "resultados_publicados"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    publicacion_id: Mapped[int] = mapped_column(ForeignKey("publicaciones.id"), unique=True)
    acta_id: Mapped[int] = mapped_column(ForeignKey("actas_comite.id"))
    listados: Mapped[list] = mapped_column(JSON, default=list)
    fecha_emision: Mapped[date] = mapped_column(Date)
    publicado_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    publicado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    archivo_id: Mapped[int | None] = mapped_column(ForeignKey("archivos.id"), nullable=True)


class ResultadoItem(Base):
    __tablename__ = "resultados_items"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    resultado_id: Mapped[int] = mapped_column(ForeignKey("resultados_publicados.id", ondelete="CASCADE"),
                                              index=True)
    listado: Mapped[str] = mapped_column(String(20))  # aprobados | lista_espera | no_procedentes
    folio: Mapped[str] = mapped_column(String(40))
    programa: Mapped[str] = mapped_column(String(160))
    nombre_censurado: Mapped[str] = mapped_column(String(200))
    fecha_solicitud: Mapped[date | None] = mapped_column(Date, nullable=True)
    estado: Mapped[str] = mapped_column(String(30))
    orden_lista_espera: Mapped[int | None] = mapped_column(Integer, nullable=True)
