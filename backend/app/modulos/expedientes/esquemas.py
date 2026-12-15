from pydantic import BaseModel, ConfigDict


class ExpedienteSalida(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    folio: str
    tramite: str
    programa: str
    delegacion: str
    estado: str = "abierto"
    persona_id: int | None = None  # quien solicitó: el portal junta en una fila los expedientes de la misma persona y programa


class DocumentoExpedienteSalida(BaseModel):
    id: int
    origen: str
    tipo: str
    etiqueta: str
    nombre_original: str
    url: str
    etapa: int


class EtapaSalida(BaseModel):
    numero: int
    nombre: str
    estado: str  # completada | actual | detenida | pendiente


class ConvocatoriaExpedienteSalida(BaseModel):
    id: int
    titulo: str
    vigencia_inicio: str
    vigencia_fin: str
    estado: str


class ExpedienteDetalle(ExpedienteSalida):
    prefolio: str | None = None
    solicitud_id: int | None = None
    solicitante: str = ""
    municipio: str = ""
    creado_en: str = ""
    convocatoria: ConvocatoriaExpedienteSalida | None = None
    documentos: list[DocumentoExpedienteSalida] = []
    paso_actual: int | None = None
    situacion: str = ""
    etapas: list[EtapaSalida] = []
