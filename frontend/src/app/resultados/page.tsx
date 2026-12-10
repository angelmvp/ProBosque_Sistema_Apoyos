"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { ResultadoPublicado } from "./ResultadoPublicado";

type Publicada = { id: number; titulo: string; programa: string; fecha_emision: string; listados: string[] };
type PorPublicar = { id: number; titulo: string; programa: string; numero_acuerdo: string; publicado: boolean };

/** HU-16 como el mockup HU16b: selector de programa y una sola tabla pública.
 *  Con permiso de publicar se agrega arriba el aviso de las convocatorias por publicar. */
export default function PaginaResultados() {
  const { tiene, cargando } = useSesion();
  const puede = tiene("resultados.publicar");
  const pedida = Number(useSearchParams().get("convocatoria")) || null;
  const [publicadas, setPublicadas] = useState<Publicada[] | null>(null);
  const [elegida, setElegida] = useState<number | null>(null);
  const [porPublicar, setPorPublicar] = useState<PorPublicar[]>([]);
  useEffect(() => {
    api.obtener<{ convocatorias: Publicada[] }>("/api/publico/resultados").then((r) => {
      setPublicadas(r.convocatorias); setElegida(r.convocatorias.some((c) => c.id === pedida) ? pedida : r.convocatorias[0]?.id ?? null);
    }).catch(() => setPublicadas([]));
  }, [pedida]);
  useEffect(() => {
    if (!puede) return;
    api.obtener<{ convocatorias: PorPublicar[] }>("/api/resultados/convocatorias")
      .then((r) => setPorPublicar(r.convocatorias.filter((c) => !c.publicado))).catch(() => setPorPublicar([]));
  }, [puede]);
  if (cargando || !publicadas) return <p>Cargando…</p>;
  // El mockup elige por programa; si un programa tiene varias convocatorias publicadas, se distinguen por título.
  const repetido = (p: string) => publicadas.filter((c) => c.programa === p).length > 1;

  return <div className="sprint2-page">
    <p className="eyebrow">HU-16 · Consulta pública (publica la Dirección de Restauración y Fomento Forestal)</p>
    <h1>Resultados de la convocatoria</h1>
    {puede && porPublicar.length > 0 && <div className="s2-mensaje">
      <strong>Por publicar:</strong>{" "}
      {porPublicar.map((c, n) => <span key={c.id}>{n > 0 && " · "}<Link className="s2-enlace" href={`/resultados/${c.id}`}>{c.programa} ({c.numero_acuerdo})</Link></span>)}
    </div>}
    {!publicadas.length ? <p className="s2-vacio">Todavía no hay resultados publicados.</p> : <>
      <div className="s2-rejilla s2-selectores">
        <label className="s2-campo">Programa
          <select value={elegida ?? ""} onChange={(e) => setElegida(Number(e.target.value))}>
            {publicadas.map((c) => <option key={c.id} value={c.id}>{c.programa}{repetido(c.programa) ? ` · ${c.titulo}` : ""}</option>)}</select></label>
      </div>
      {elegida && <ResultadoPublicado id={elegida} tablaAbierta={puede} />}
    </>}
  </div>;
}
