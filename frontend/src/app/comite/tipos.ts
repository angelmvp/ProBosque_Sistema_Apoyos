/** HU-15: forma de lo que devuelve la API del comité. */
export type Acuerdo = { solicitud_id: number; expediente_id: number | null; posicion: number; folio: string; nombre: string; puntaje: number; monto: string; tecnico_procede: boolean;
  propuesta: { resultado: string; motivo: string; orden_lista_espera: number | null };
  decision: string; motivo: string; modifica_propuesta: boolean; orden_lista_espera: number | null; juridico_procedente: boolean };
export type Integrante = { id: number; nombre: string; cargo: string; presente: boolean; voto: string | null };
export type Detalle = {
  convocatoria: { programa: string; titulo: string };
  priorizacion: { estado: string; presupuesto_total: string; presupuesto_publicado: string; monto_autorizado: string; monto_autorizado_editado: boolean; editable: boolean };
  acta: { estado: string; numero_acuerdo: string; fecha_sesion: string | null; quorum_requerido: number };
  integrantes: Integrante[]; acuerdos: Acuerdo[]; nota: string;
  listados: { aprobados: { folio: string; nombre: string }[]; lista_espera: { folio: string; nombre: string }[]; no_procedentes: { folio: string; nombre: string; motivo: string }[] };
  resumen: { aprobadas: number; monto_aprobado: string; presentes: number; a_favor: number; en_contra: number; abstencion: number };
};
export const DECISION: Record<string, string> = { aprobada: "Aprobada", lista_espera: "Lista de espera", no_aprobada: "No aprobada" };
export const PROPUESTA: Record<string, string> = { asignada: "Asignada", lista_espera: "Lista de espera" };
