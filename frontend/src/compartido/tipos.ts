export type EstadoPrograma = "vigente" | "historica" | "sin_convocatoria";
export type EstadoPublicacion = "borrador" | "programada" | "vigente" | "historica";

export interface PublicacionResumen {
  id: number; titulo: string; vigencia_inicio: string; vigencia_fin: string;
  estado: EstadoPublicacion; url_pdf: string | null; url_visor: string | null;
  publicada_en: string | null; archivos: ArchivoPublicacion[];
}
export interface ArchivoPublicacion {
  id: number; tipo: TipoArchivo; nombre_tipo: string; etiqueta: string;
  nombre_original: string; extension: string; url: string;
}
export type TipoArchivo = "convocatoria" | "reglas_operacion" | "formato" | "anexo" | "otro";
export interface ProgramaPortal {
  clave: string; nombre: string; estado: EstadoPrograma; convocatoria_abierta: boolean;
  publicacion: PublicacionResumen | null; ultima_publicada: PublicacionResumen | null;
  solicitud_en_linea?: boolean;
}
export interface Formato { clave: string; nombre: string; url: string }
export interface Delegacion {
  id: number; clave: string; nombre: string; descripcion: string; domicilio: string | null; telefono: string | null; horario: string | null;
}
export interface DetallePrograma extends ProgramaPortal { formatos: Formato[]; delegacion: Delegacion | null; municipio: Municipio | null }
export interface Region { id: number; clave: string; nombre: string }
export interface Municipio { id: number; nombre: string; region_id: number }
export interface PublicacionAdmin extends PublicacionResumen {
  programa_clave: string; programa_nombre: string; nombre_archivo: string | null;
  presupuesto_total: string | null; tarifa_por_ha: string | null;
}
export interface OpcionMenu { clave: string; etiqueta: string; ruta: string }
export interface Sesion {
  nombre: string; apellido_paterno: string; apellido_materno: string; nombre_completo: string;
  correo: string; rol: { clave: string; nombre: string };
  region: Region | null; permisos: string[]; menu: OpcionMenu[]; bloques: BloqueInicio[]; minutos_inactividad: number;
}
export interface BloqueInicio {
  clave: string; titulo: string; descripcion: string; ruta: string;
}
export type EstadoSolicitud = "borrador" | "enviada" | "recibida" | "con_faltantes" | "desechada" | "no_procedente" | "dictaminada"
  | "factible" | "aprobada" | "lista_espera" | "no_aprobada";
export interface ConvocatoriaSolicitud {
  id: number; titulo: string; vigencia_inicio: string; vigencia_fin: string;
}
export interface Solicitud {
  id: number; prefolio: string | null; programa: string; programa_clave: string; municipio: string; delegacion: string;
  estado: EstadoSolicitud; creada_en: string; enviada_en: string | null;
  recibida_en: string | null; folio: string | null; faltantes: RequisitoSolicitud[];
  datos_501: Record<string, unknown>; datos_502: Record<string, unknown>;
  aviso_privacidad: boolean; nombre_solicitante: string; correo_solicitante: string;
  acuse_disponible: boolean; descarga_word_activa: boolean; acuse_envio_disponible: boolean; estado_contrato?: string | null; firma_rechazada?: boolean; observacion_recepcion: string;
  anio_convocatoria: number | null; anios_refrendo: number[];
  convocatoria: ConvocatoriaSolicitud | null;
}
export interface RequisitoSolicitud {
  clave: string; nombre: string; descripcion: string; obligatorio: boolean;
  numero: number | null; grupo: string; aplica: boolean; entregado: boolean; observacion: string;
  resultado?: "cumple" | "no_cumple" | null;
  archivo_id?: number | null; archivo_nombre?: string | null; archivo_tamano?: number | null;
  url_archivo?: string | null;
}

export interface FaltanteRequerimiento { clave: string; nombre: string; motivo: string }
export interface Requerimiento {
  id: number; estado: "abierto" | "cumplido" | "vencido"; situacion: "en_plazo" | "por_vencer" | "vencido" | "cumplido";
  dias_restantes: number; fecha_limite: string; plazo_dias_habiles: number;
  faltantes: FaltanteRequerimiento[]; mensaje: string;
}
