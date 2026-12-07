"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { PantallaAccesoDenegado, ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { id: number; titulo: string; programa: string; presupuesto_total: string | null; cupos_maximos: number | null;
  tarifa_por_ha: string | null; datos_completos: boolean; factibles: number; con_puntaje: number; propuesta: string | null };
const ETIQUETA: Record<string, string> = { propuesta: "Propuesta generada", enviada_comite: "Enviada al comité", cerrada: "Cerrada por el comité" };

function Contenido() {
  const [filas, setFilas] = useState<Fila[] | null>(null);
  const [denegado, setDenegado] = useState(false);
  useEffect(() => {
    api.obtener<{ convocatorias: Fila[] }>("/api/priorizacion/convocatorias").then((r) => setFilas(r.convocatorias))
      .catch((e) => { if (e instanceof ErrorApi && e.estado === 403) setDenegado(true); else setFilas([]); });
  }, []);
  if (denegado) return <PantallaAccesoDenegado />;
  if (!filas) return <p>Cargando…</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-13 y HU-14 · Dirección</p>
    <h1>Priorización</h1>
    <p className="nota">Puntajes y montos con valores de referencia (ficticios en la demostración).</p>
    {!filas.length ? <p className="s2-vacio">Todavía no hay solicitudes factibles en ninguna convocatoria.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Convocatoria</th><th>Presupuesto</th><th>Cupos</th><th>Tarifa/ha</th><th>Factibles</th><th>Propuesta</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.id}>
          <td>{f.programa}<br /><span className="nota">{f.titulo}</span></td>
          <td>{dinero(f.presupuesto_total)}</td><td>{f.cupos_maximos ?? "—"}</td><td>{dinero(f.tarifa_por_ha)}</td>
          <td>{f.factibles} ({f.con_puntaje} con puntaje){!f.datos_completos && <><br /><span className="s2-etiqueta s2-aviso">Faltan presupuesto, cupos o tarifa</span></>}</td>
          <td>{f.propuesta ? ETIQUETA[f.propuesta] : "Sin propuesta"}</td>
          <td><Link className="s2-enlace" href={`/priorizacion/${f.id}`}>Abrir</Link></td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaPriorizacion() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
