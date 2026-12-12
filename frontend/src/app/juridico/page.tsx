"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { PantallaAccesoDenegado, ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { solicitud_id: number; folio: string; programa: string; municipio: string;
  en_listado_incumplidos: boolean; estado: string };
type Emitido = { solicitud_id: number; folio: string; programa: string; municipio: string; resultado: string;
  sancion_profepa: boolean; emitido_en: string; estado_solicitud: string };

function Contenido() {
  const [filas, setFilas] = useState<Fila[] | null>(null);
  const [emitidos, setEmitidos] = useState<Emitido[]>([]);
  const [denegado, setDenegado] = useState(false);
  useEffect(() => {
    api.obtener<{ pendientes: Fila[] }>("/api/juridico/pendientes").then((r) => setFilas(r.pendientes))
      .catch((e) => { if (e instanceof ErrorApi && e.estado === 403) setDenegado(true); else setFilas([]); });
    api.obtener<{ emitidos: Emitido[] }>("/api/juridico/emitidos").then((r) => setEmitidos(r.emitidos)).catch(() => setEmitidos([]));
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

    {/* Pedido del equipo: consultar los dictámenes jurídicos ya emitidos (se abren en solo lectura, con su PDF). */}
    <h2>Dictámenes emitidos</h2>
    {!emitidos.length ? <p className="s2-vacio">Todavía no hay dictámenes jurídicos emitidos.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio</th><th>Programa</th><th>Municipio</th><th>Resultado</th><th>Sanción PROFEPA</th><th>Emitido</th><th></th></tr></thead>
        <tbody>{emitidos.map((f) => <tr key={f.solicitud_id}>
          <td>{f.folio}</td><td>{f.programa}</td><td>{f.municipio}</td>
          <td>{f.resultado === "procedente"
            ? <span className="s2-etiqueta s2-exito">Procede</span>
            : <span className="s2-etiqueta s2-error">No procede</span>}</td>
          <td>{f.sancion_profepa ? "Sí" : "No"}</td>
          <td>{new Date(f.emitido_en).toLocaleString("es-MX")}</td>
          <td><Link className="s2-enlace" href={`/juridico/${f.solicitud_id}`}>Ver</Link></td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaJuridico() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
