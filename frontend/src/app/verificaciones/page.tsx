"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { solicitud_id: number; folio: string; programa: string; nombre: string; minimo: string; requiere_informe: boolean; tiene_informe: boolean; lista: boolean };

function Contenido() {
  const [filas, setFilas] = useState<Fila[] | null>(null);
  useEffect(() => { api.obtener<{ solicitudes: Fila[] }>("/api/cumplimiento/pendientes").then((r) => setFilas(r.solicitudes)).catch(() => setFilas([])); }, []);
  if (!filas) return <p>Cargando…</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-21 · Delegación</p>
    <h1>Verificación en campo</h1>
    <p className="nota">Solicitudes con contrato firmado. En Capturando Carbono y SAH se verifica después del informe final; en Manejo Forestal se revisa el entregable.</p>
    {!filas.length ? <p className="s2-vacio">No hay solicitudes por verificar.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio</th><th>Programa</th><th>Persona</th><th>Mínimo</th><th>Informe final</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.solicitud_id}><td>{f.folio}</td><td>{f.programa}</td><td>{f.nombre}</td><td>{f.minimo} %</td>
          <td>{f.requiere_informe ? (f.tiene_informe ? "Entregado" : "Pendiente") : "No aplica"}</td>
          <td>{f.lista ? <Link className="s2-enlace" href={`/verificaciones/${f.solicitud_id}`}>Verificar</Link> : <span className="nota">Espera el informe</span>}</td></tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaVerificaciones() { return <ProtegidaPorSesion permisos={["cumplimiento.verificar", "cumplimiento.visitar"]}><Contenido /></ProtegidaPorSesion>; }
