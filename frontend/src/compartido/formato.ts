export function fechaCorta(iso: string | null | undefined): string {
  if (!iso) return "—";
  const [a, m, d] = iso.slice(0, 10).split("-");
  return `${d}/${m}/${a}`;
}

export const ETIQUETA_ESTADO: Record<string, string> = {
  vigente: "Convocatoria abierta",
  historica: "Convocatoria concluida",
  sin_convocatoria: "Sin convocatoria abierta",
  borrador: "Borrador",
  programada: "Programada",
};

/** Muestra un monto que el servidor envía como texto (Decimal) en pesos mexicanos. */
export function dinero(valor: string | null | undefined): string {
  if (valor === null || valor === undefined || valor === "") return "—";
  return Number(valor).toLocaleString("es-MX", { style: "currency", currency: "MXN" });
}
