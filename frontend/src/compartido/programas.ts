import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import type { ProgramaPortal } from "@/compartido/tipos";

const BASE: [string, string][] = [
  ["capturando_carbono", "Capturando Carbono"],
  ["plantaciones_sustentables", "Plantaciones Sustentables"],
  ["restauracion_hidrologico_forestal", "Restauración Hidrológico-Forestal"],
];
const OPCIONALES = ["servicios_ambientales_hidrologicos", "manejo_forestal_sustentable"];

/** Programas para los filtros: CC, PS y RHF, más SAH y MFS solo si el servidor los tiene prendidos. */
export function useFiltroProgramas(): [string, string][] {
  const [lista, setLista] = useState(BASE);
  useEffect(() => {
    api.obtener<ProgramaPortal[]>("/api/publico/programas")
      .then((r) => setLista([...BASE, ...r.filter((p) => OPCIONALES.includes(p.clave) && p.solicitud_en_linea)
        .map((p): [string, string] => [p.clave, p.nombre])]))
      .catch(() => {});
  }, []);
  return lista;
}
