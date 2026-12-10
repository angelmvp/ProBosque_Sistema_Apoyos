"use client";

import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { TablaResultados } from "./TablaResultados";
import { ResultadoPublico } from "./tipos";

/** HU-16 (mockup HU16b): tabla pública de una convocatoria publicada, con la descarga del PDF debajo. */
export function ResultadoPublicado({ id }: { id: number }) {
  const [r, setR] = useState<ResultadoPublico | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    setR(null); setError(false);
    api.obtener<ResultadoPublico>(`/api/publico/resultados/${id}`).then(setR).catch(() => setError(true));
  }, [id]);
  if (error) return <p className="aviso">Los resultados de esta convocatoria todavía no se han publicado.</p>;
  if (!r) return <p>Cargando…</p>;
  return <>
    <section className="tarjeta">
      <p className="nota">{r.convocatoria.titulo} · Fecha de emisión {fechaCorta(r.fecha_emision)}</p>
      <TablaResultados filas={r.items} listados={r.listados} />
      <p className="s2-nota">{r.nota}</p>
    </section>
    <div className="acciones"><a className="s2-boton secundario" href={`/api/publico/resultados/${id}/pdf?descargar=true`} download={`resultados-${id}.pdf`}>Descargar resultados en PDF</a></div>
  </>;
}
