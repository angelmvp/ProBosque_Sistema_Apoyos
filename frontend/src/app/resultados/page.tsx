"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Publicada = { id: number; titulo: string; programa: string; fecha_emision: string; listados: string[] };
type PorPublicar = { id: number; titulo: string; programa: string; numero_acuerdo: string; publicado: boolean };

/** HU-16: consulta pública de resultados. Con permiso de publicar, se agregan las convocatorias por publicar. */
export default function PaginaResultados() {
  const { tiene, cargando } = useSesion();
  const puede = tiene("resultados.publicar");
  const [publicadas, setPublicadas] = useState<Publicada[] | null>(null);
  const [porPublicar, setPorPublicar] = useState<PorPublicar[]>([]);
  useEffect(() => {
    api.obtener<{ convocatorias: Publicada[] }>("/api/publico/resultados").then((r) => setPublicadas(r.convocatorias)).catch(() => setPublicadas([]));
  }, []);
  useEffect(() => {
    if (!puede) return;
    api.obtener<{ convocatorias: PorPublicar[] }>("/api/resultados/convocatorias")
      .then((r) => setPorPublicar(r.convocatorias.filter((c) => !c.publicado))).catch(() => setPorPublicar([]));
  }, [puede]);
  if (cargando || !publicadas) return <p>Cargando…</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-16 · Consulta pública{puede ? " · Rol: Dirección" : ""}</p>
    <h1>Resultados de convocatorias</h1>
    {puede && <section className="tarjeta"><h2>Por publicar</h2>
      {!porPublicar.length ? <p className="s2-vacio">No hay convocatorias con acta emitida pendientes de publicar.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla">
          <thead><tr><th>Convocatoria</th><th>Acta</th><th></th></tr></thead>
          <tbody>{porPublicar.map((c) => <tr key={c.id}>
            <td>{c.programa}<br /><span className="nota">{c.titulo}</span></td><td>{c.numero_acuerdo}</td>
            <td><Link className="s2-enlace" href={`/resultados/${c.id}`}>Revisar y publicar</Link></td></tr>)}</tbody></table></div>}
    </section>}
    <section className="tarjeta"><h2>Publicados</h2>
      {!publicadas.length ? <p className="s2-vacio">Todavía no hay resultados publicados.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla">
          <thead><tr><th>Programa</th><th>Convocatoria</th><th>Emisión</th><th></th></tr></thead>
          <tbody>{publicadas.map((c) => <tr key={c.id}>
            <td>{c.programa}</td><td>{c.titulo}</td><td>{fechaCorta(c.fecha_emision)}</td>
            <td><Link className="s2-enlace" href={`/resultados/${c.id}`}>Ver resultados</Link></td></tr>)}</tbody></table></div>}
    </section>
  </div>;
}
