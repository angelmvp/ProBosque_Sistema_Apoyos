"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { solicitud_id: number; folio: string; programa: string; municipio: string;
  superficie_declarada_ha: number | null; poligono: { superficie_calculada_ha: number; elegible: boolean } | null };

function Contenido() {
  const [filas, setFilas] = useState<Fila[]>([]);
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { api.obtener<Fila[]>("/api/poligonos/pendientes").then(setFilas).catch((e) => setMensaje(e.message)); }, []);
  return <div className="sprint2-page">
    <p className="eyebrow">HU-10 · Polígonos de predios</p>
    <h1>Polígonos georreferenciados</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {!filas.length ? <p className="s2-vacio">No hay solicitudes con folio.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio</th><th>Programa</th><th>Municipio</th><th>Declarada (ha)</th><th>Polígono</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.solicitud_id}>
          <td>{f.folio}</td><td>{f.programa}</td><td>{f.municipio}</td><td>{f.superficie_declarada_ha ?? "—"}</td>
          <td>{f.poligono ? <span className={`s2-etiqueta ${f.poligono.elegible ? "s2-exito" : "s2-error"}`}>
            {f.poligono.superficie_calculada_ha.toFixed(4)} ha · {f.poligono.elegible ? "elegible" : "no elegible"}</span> : "Sin capturar"}</td>
          <td><Link className="s2-enlace" href={`/poligonos/${f.solicitud_id}`}>Abrir</Link></td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaPoligonos() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
