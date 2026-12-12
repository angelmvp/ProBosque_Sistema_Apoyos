"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Pendiente = { solicitud_id: number; folio: string; programa: string; nombre: string; motivo: string; monto_liberado: string; candidatas: number; con_cabida: number };
type Aplicada = { baja_folio: string; sustituta_folio: string; monto_aprobado: string; aplicada_en: string };

function Contenido() {
  const [d, setD] = useState<{ pendientes: Pendiente[]; aplicadas: Aplicada[] } | null>(null);
  const [error, setError] = useState("");
  useEffect(() => { api.obtener<{ pendientes: Pendiente[]; aplicadas: Aplicada[] }>("/api/sustituciones").then(setD).catch((e) => setError(e.message)); }, []);
  if (!d) return <p>{error || "Cargando…"}</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-35 · Dirección de programa</p>
    <h1>Sustitución de beneficiario</h1>
    <section className="tarjeta"><h2>Bajas por sustituir</h2>
      {!d.pendientes.length ? <p className="s2-vacio">No hay bajas pendientes de sustitución.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Folio</th><th>Programa</th><th>Persona</th><th>Motivo</th><th>Recurso liberado</th><th>Lista de espera</th><th></th></tr></thead>
          <tbody>{d.pendientes.map((b) => <tr key={b.solicitud_id}><td>{b.folio}</td><td>{b.programa}</td><td>{b.nombre}</td><td>{b.motivo}</td><td>{dinero(b.monto_liberado)}</td>
            <td>{b.candidatas} ({b.con_cabida} caben)</td><td><Link href={`/sustituciones/${b.solicitud_id}`}>Sustituir</Link></td></tr>)}</tbody></table></div>}
    </section>
    <section className="tarjeta"><h2>Sustituciones aplicadas</h2>
      {!d.aplicadas.length ? <p className="s2-vacio">Todavía no hay sustituciones.</p> :
        <ul>{d.aplicadas.map((s, i) => <li key={i}>{s.sustituta_folio} sustituyó a {s.baja_folio} con {dinero(s.monto_aprobado)} el {fechaCorta(s.aplicada_en)}.</li>)}</ul>}
    </section>
  </div>;
}
export default function PaginaSustituciones() { return <ProtegidaPorSesion permiso="sustituciones.ver"><Contenido /></ProtegidaPorSesion>; }
