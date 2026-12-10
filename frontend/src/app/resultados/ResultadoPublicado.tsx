"use client";

import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { VisorPdf } from "@/compartido/VisorPdf";
import { TablaResultados } from "./TablaResultados";
import { ResultadoPublico } from "./tipos";

/** HU-16 (mockup HU16b): resultados publicados de una convocatoria. Pedido del equipo (2026-12-10): al público se le
 *  muestra el PDF en el visor y la tabla queda oculta tras un botón; la Dirección (`tablaAbierta`) ve las dos. */
export function ResultadoPublicado({ id, tablaAbierta = false }: { id: number; tablaAbierta?: boolean }) {
  const [r, setR] = useState<ResultadoPublico | null>(null);
  const [error, setError] = useState(false);
  const [verTabla, setVerTabla] = useState(false);
  useEffect(() => {
    setR(null); setError(false); setVerTabla(false);
    api.obtener<ResultadoPublico>(`/api/publico/resultados/${id}`).then(setR).catch(() => setError(true));
  }, [id]);
  if (error) return <p className="aviso">Los resultados de esta convocatoria todavía no se han publicado.</p>;
  if (!r) return <p>Cargando…</p>;
  const tabla = tablaAbierta || verTabla;
  return <section className="tarjeta">
    <p className="nota">{r.convocatoria.titulo} · Fecha de emisión {fechaCorta(r.fecha_emision)}</p>
    <VisorPdf ruta={`/api/publico/resultados/${id}/pdf`} titulo={`Resultados: ${r.convocatoria.titulo}`}
      nombreDescarga={`resultados-${id}.pdf`} alto="75vh"
      extra={!tablaAbierta && <button className="s2-boton secundario s2-separado" onClick={() => setVerTabla(!verTabla)}
        aria-expanded={verTabla}>{verTabla ? "Ocultar tabla de resultados" : "Ver tabla de resultados"}</button>} />
    {tabla && <TablaResultados filas={r.items} listados={r.listados} />}
    <p className="s2-nota">{r.nota}</p>
  </section>;
}
