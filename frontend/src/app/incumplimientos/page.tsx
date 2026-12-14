"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Caso = { solicitud_id: number; folio: string; programa: string; nombre: string; estado: string;
  verificacion: { cumple: boolean; porcentaje: string; minimo: string } | null };
type Registrada = { id: number; solicitud_id: number; folio: string; causa_texto: string; accion_texto: string; estado: string;
  estado_solicitud: string; registrada_en: string };

function Contenido() {
  const [d, setD] = useState<{ casos: Caso[]; registradas: Registrada[] } | null>(null);
  const [error, setError] = useState("");
  const [programa, setPrograma] = useState("");
  useEffect(() => {
    api.obtener<{ casos: Caso[]; registradas: Registrada[] }>(`/api/incidencias${programa ? `?programa=${programa}` : ""}`)
      .then(setD).catch((e) => setError(e.message));
  }, [programa]);
  if (!d) return <p>{error || "Cargando…"}</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-25 · Unidad Jurídica</p>
    <h1>Incumplimientos, suspensiones y bajas</h1>
    <p className="nota">Primero aparecen los posibles incumplimientos de la verificación en campo (HU-21).</p>
    <label className="s2-campo">Programa
      <select value={programa} onChange={(e) => setPrograma(e.target.value)}>
        <option value="">Todos</option>
        <option value="capturando_carbono">Capturando Carbono</option>
        <option value="plantaciones_sustentables">Plantaciones Sustentables</option>
        <option value="restauracion_hidrologico_forestal">Restauración Hidrológico Forestal</option>
      </select></label>
    <section className="tarjeta"><h2>Casos</h2>
      {!d.casos.length ? <p className="s2-vacio">No hay solicitudes contratadas o con incidencias.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Folio</th><th>Programa</th><th>Persona</th><th>Estado</th><th>Verificación</th><th></th></tr></thead>
          <tbody>{d.casos.map((c) => <tr key={c.solicitud_id}><td>{c.folio}</td><td>{c.programa}</td><td>{c.nombre}</td>
            <td><span className={`s2-etiqueta ${c.estado === "posible_incumplimiento" ? "s2-error" : c.estado === "suspendida" ? "s2-aviso" : "s2-neutro"}`}>{c.estado.replace("_", " ")}</span></td>
            <td>{c.verificacion ? `${c.verificacion.cumple ? "Cumple" : "No cumple"} (${c.verificacion.porcentaje} % de ${c.verificacion.minimo} %)` : "—"}</td>
            <td><Link href={`/incumplimientos/${c.solicitud_id}`}>Abrir</Link></td></tr>)}</tbody></table></div>}
    </section>
    <section className="tarjeta"><h2>Incidencias registradas</h2>
      {!d.registradas.length ? <p className="s2-vacio">Todavía no hay incidencias.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Folio</th><th>Causa</th><th>Acción</th><th>Estado</th><th>Fecha</th></tr></thead>
          <tbody>{d.registradas.map((i) => <tr key={i.id}><td><Link href={`/incumplimientos/${i.solicitud_id}`}>{i.folio}</Link></td><td>{i.causa_texto}</td>
            <td>{i.accion_texto}</td><td>{i.estado}</td><td>{fechaCorta(i.registrada_en)}</td></tr>)}</tbody></table></div>}
    </section>
  </div>;
}
export default function PaginaIncumplimientos() { return <ProtegidaPorSesion permiso="incidencias.ver"><Contenido /></ProtegidaPorSesion>; }
