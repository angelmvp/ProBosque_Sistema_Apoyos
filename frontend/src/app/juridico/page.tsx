"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { PantallaAccesoDenegado, ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { solicitud_id: number; folio: string; programa: string; municipio: string;
  en_listado_incumplidos: boolean; estado: string };

function Contenido() {
  const [filas, setFilas] = useState<Fila[] | null>(null);
  const [denegado, setDenegado] = useState(false);
  useEffect(() => {
    api.obtener<{ pendientes: Fila[] }>("/api/juridico/pendientes").then((r) => setFilas(r.pendientes))
      .catch((e) => { if (e instanceof ErrorApi && e.estado === 403) setDenegado(true); else setFilas([]); });
  }, []);
  if (denegado) return <PantallaAccesoDenegado />;
  if (!filas) return <p>Cargando…</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-12 · Unidad Jurídica</p>
    <h1>Dictamen jurídico</h1>
    <p className="nota">Solicitudes con dictamen técnico favorable.</p>
    {!filas.length ? <p className="s2-vacio">No hay solicitudes por dictaminar jurídicamente.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio</th><th>Programa</th><th>Municipio</th><th>Catálogo de incumplidos</th><th>Dictamen</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.solicitud_id}>
          <td>{f.folio}</td><td>{f.programa}</td><td>{f.municipio}</td>
          <td>{f.en_listado_incumplidos ? <span className="s2-etiqueta s2-aviso">Coincidencia</span> : "Sin coincidencia"}</td>
          <td>{f.estado === "borrador" ? "Borrador" : "Sin dictamen"}</td>
          <td><Link className="s2-enlace" href={`/juridico/${f.solicitud_id}`}>Abrir</Link></td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaJuridico() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
