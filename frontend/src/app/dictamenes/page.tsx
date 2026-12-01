"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { PantallaAccesoDenegado, ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { solicitud_id: number; folio: string; programa: string; municipio: string; expediente_completo: boolean;
  pendientes: string[]; estado: string; resultado: string };

function Contenido() {
  const [filas, setFilas] = useState<Fila[] | null>(null);
  const [denegado, setDenegado] = useState(false);
  useEffect(() => {
    api.obtener<{ dictamenes: Fila[] }>("/api/dictamenes").then((r) => setFilas(r.dictamenes))
      .catch((e) => { if (e instanceof ErrorApi && e.estado === 403) setDenegado(true); else setFilas([]); });
  }, []);
  if (denegado) return <PantallaAccesoDenegado />;
  if (!filas) return <p>Cargando…</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-11 · Dictamen técnico</p>
    <h1>Dictámenes técnicos</h1>
    {!filas.length ? <p className="s2-vacio">No hay expedientes por dictaminar.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio</th><th>Programa</th><th>Municipio</th><th>Expediente</th><th>Dictamen</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.solicitud_id}>
          <td>{f.folio}</td><td>{f.programa}</td><td>{f.municipio}</td>
          <td>{f.expediente_completo ? <span className="s2-etiqueta s2-exito">Completo</span> : <span className="s2-etiqueta s2-aviso" title={f.pendientes.join(" ")}>Incompleto</span>}</td>
          <td>{f.estado === "emitido" ? (f.resultado === "procede" ? "Procede" : "No procede") : f.estado === "borrador" ? "Borrador" : "Sin dictamen"}</td>
          <td><Link className="s2-enlace" href={`/dictamenes/${f.solicitud_id}`}>Abrir</Link></td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaDictamenes() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
