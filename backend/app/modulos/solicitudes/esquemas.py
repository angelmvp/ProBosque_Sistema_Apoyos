from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class SolicitudCrear(BaseModel):
    programa_id: int
    municipio_id: int


class FormularioSolicitud(BaseModel):
    datos_501: dict | None = None
    datos_502: dict | None = None
    aviso_privacidad: bool | None = None


class SolicitudSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    prefolio: str | None = None
    programa: str
    programa_clave: str = ""
    municipio: str
    delegacion: str
    estado: str
    creada_en: datetime
    enviada_en: datetime | None = None
    recibida_en: datetime | None = None
    folio: str | None = None
    faltantes: list[dict] = Field(default_factory=list)
    datos_501: dict = Field(default_factory=dict)
    datos_502: dict = Field(default_factory=dict)
    aviso_privacidad: bool = False
    nombre_solicitante: str = ""
    correo_solicitante: str = ""
    acuse_disponible: bool = False
    descarga_word_activa: bool = False
    acuse_envio_disponible: bool = False
    # Estado del contrato una vez liberado para firma (HU-18); None mientras no se le muestre a la persona.
    estado_contrato: str | None = None
    firma_rechazada: bool = False
    observacion_recepcion: str = ""
    anio_convocatoria: int | None = None
    anios_refrendo: list[int] = Field(default_factory=list)
    convocatoria: dict | None = None


class DocumentoSalida(BaseModel):
    requisito: str
    nombre: str
    entregado: bool
    observacion: str = ""
