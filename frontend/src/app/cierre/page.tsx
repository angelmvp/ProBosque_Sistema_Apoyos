"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { id: number; titulo: string; programa: string; cerrada: boolean; cerrada_en: string | null; bloqueos: number };

function Contenido() {
  const [filas, setFilas] = useState<Fila[] | null>(null);
  useEffect(() => { api.obtener<{ convocatorias: Fila[] }>("/api/cierre/convocatorias").then((r) => setFilas(r.convocatorias)).catch(() => setFilas([])); }, []);
  if (!filas) return <p>Cargando…</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-26 · Dirección General</p>
    <h1>Cierre del ejercicio</h1>
    {!filas.length ? <p className="s2-vacio">Ninguna convocatoria tiene acta emitida todavía.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Convocatoria</th><th>Programa</th><th>Situación</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.id}><td>{f.titulo}</td><td>{f.programa}</td>
          <td>{f.cerrada ? <span className="s2-etiqueta s2-exito">Cerrada {fechaCorta(f.cerrada_en)}</span> : f.bloqueos ? <span className="s2-etiqueta s2-aviso">{f.bloqueos} bloqueo(s)</span> : <span className="s2-etiqueta s2-neutro">Abierta</span>}</td>
          <td><Link className="s2-enlace" href={`/cierre/${f.id}`}>Abrir</Link></td></tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaCierre() { return <ProtegidaPorSesion permiso="cierre.ejecutar"><Contenido /></ProtegidaPorSesion>; }
