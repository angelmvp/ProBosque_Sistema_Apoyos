/** HU-13 y HU-14: forma de lo que devuelve la API de priorización. */
export type Criterio = { clave: string; criterio: string; puntos: number; maximo: number; origen: string; dato: string };
export type Puntajes = {
  convocatoria: { programa: string; titulo: string; presupuesto_total: string | null;
    tarifa_por_ha: string | null; datos_completos: boolean; propuesta: string | null };
  puntajes: { solicitud_id: number; folio: string; nombre: string; puntaje: { total: number; maximo: number; congelado: boolean; detalle: Criterio[] } | null }[];
  nota: string;
};
export type Propuesta = {
  estado: string; presupuesto_total: string; presupuesto_publicado: string; monto_autorizado: string | null; monto_editable: boolean; total_asignado: string; asignadas: number; nota: string;
  items: { solicitud_id: number; posicion: number; folio: string; nombre: string; puntaje: number; monto: string;
    resultado_propuesto: string; motivo: string; orden_lista_espera: number | null; presupuesto_restante: string }[];
};

/** Encabezado corto de cada criterio para las columnas del mockup HU13 (el nombre completo va en el title). */
export const COLUMNA_CRITERIO: Record<string, string> = {
  superficie: "Superficie", zona_prioritaria: "Zona prioritaria", sin_sobreposicion: "Sin sobreposición",
  sin_sancion_profepa: "Sin sanción PROFEPA", comunidad_indigena: "Comunidad indígena",
  grupo_vulnerable: "Grupo vulnerable", primera_vez: "Primera vez",
};
