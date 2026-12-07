"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { solicitud_id: number; folio: string; programa: string; nombre: string };

function Contenido() {
  const [filas, setFilas] = useState<Fila[] | null>(null);
  useEffect(() => { api.obtener<{ solicitudes: Fila[] }>("/api/apoyos/pendientes").then((r) => setFilas(r.solicitudes)).catch(() => setFilas([])); }, []);
  if (!filas) return <p>Cargando…</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-22 · Finanzas</p>
    <h1>Apoyos y ministraciones</h1>
    <p className="nota">Solicitudes con contrato firmado que todavía no tienen cálculo de apoyo.</p>
    {!filas.length ? <p className="s2-vacio">No hay solicitudes por calcular.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio</th><th>Programa</th><th>Persona</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.solicitud_id}><td>{f.folio}</td><td>{f.programa}</td><td>{f.nombre}</td>
          <td><Link className="s2-enlace" href={`/apoyos/${f.solicitud_id}`}>Calcular</Link></td></tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaApoyos() { return <ProtegidaPorSesion permiso="apoyos.calcular"><Contenido /></ProtegidaPorSesion>; }
