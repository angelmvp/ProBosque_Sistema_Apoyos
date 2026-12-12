/** HU-16: forma de lo que devuelve la API de resultados. */
export type FilaResultado = {
  listado: string; folio: string; programa: string; nombre: string; fecha_solicitud: string | null;
  estado: string; estado_texto: string; lugar_lista_espera: number | null;
};
export type Conteos = { aprobados: number; lista_espera: number; no_procedentes: number };
export type ResultadoPublico = {
  convocatoria: { id: number; titulo: string; programa: string };
  fecha_emision: string; publicado_en: string; listados: string[]; conteos: Conteos; items: FilaResultado[]; nota: string;
};
export const LISTADOS: { clave: keyof Conteos; titulo: string }[] = [
  { clave: "aprobados", titulo: "Aprobados" },
  { clave: "lista_espera", titulo: "Lista de espera" },
  { clave: "no_procedentes", titulo: "No procedentes" },
];
