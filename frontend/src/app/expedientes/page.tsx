"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

// Filtro y columna «Estado» de la lista. Ocultos por pedido del equipo; vuelven con ESTADOS_EXPEDIENTES_VISIBLES=true.
const ESTADOS_VISIBLES = process.env.NEXT_PUBLIC_ESTADOS_EXPEDIENTES_VISIBLES === "true";

interface Expediente { id: number; folio: string; programa: string; delegacion: string; tramite: string; estado: string; persona_id: number | null }

/** Una persona con varias solicitudes en el mismo programa (refrendo) tiene un solo expediente: se junta en una fila.
 * Por dentro siguen siendo un expediente por convocatoria; cada folio abre el suyo. */
function juntarPorPersona(lista: Expediente[]): Expediente[][] {
  const grupos = new Map<string, Expediente[]>();
  for (const e of lista) {
    const clave = e.persona_id === null ? `solo-${e.id}` : `${e.programa}|${e.persona_id}`;
    grupos.set(clave, [...(grupos.get(clave) ?? []), e]);
  }
  return [...grupos.values()].map((g) => [...g].sort((a, b) => a.id - b.id));
}

function Contenido() {
  const { tiene } = useSesion();
  const [expedientes, setExpedientes] = useState<Expediente[] | null>(null);
  const [error, setError] = useState("");
  const [filtro, setFiltro] = useState({ programa: "", estado: "" });
  useEffect(() => {
    api.obtener<Expediente[]>("/api/expedientes").then(setExpedientes)
      .catch((e) => setError(e instanceof ErrorApi ? e.message : "Error al cargar."));
  }, []);
  // Pedido del equipo: filtros por programa y estado; las opciones salen de los expedientes visibles.
  const opciones = (campo: "programa" | "estado") => [...new Set((expedientes ?? []).map((e) => e[campo]))].sort();
  const filas = (expedientes ?? []).filter((e) => (!filtro.programa || e.programa === filtro.programa)
    && (!filtro.estado || e.estado === filtro.estado));
  return (
    <div className="sprint2-page">
      <h1>{tiene("expedientes.ver_todos") ? "Todos los expedientes" : "Expedientes de mi delegación"}</h1>
      {error && <div className="error">{error}</div>}
      {expedientes?.length === 0 && <div className="aviso">No hay expedientes para mostrar.</div>}
      {!!expedientes?.length && (
        <div className="s2-filtros-recepcion">
          <label className="s2-campo"><span>Programa</span>
            <select value={filtro.programa} onChange={(e) => setFiltro({ ...filtro, programa: e.target.value })}>
              <option value="">Todos</option>
              {opciones("programa").map((v) => <option key={v} value={v}>{v}</option>)}
            </select></label>
          {ESTADOS_VISIBLES && <label className="s2-campo"><span>Estado</span>
            <select value={filtro.estado} onChange={(e) => setFiltro({ ...filtro, estado: e.target.value })}>
              <option value="">Todos</option>
              {opciones("estado").map((v) => <option key={v} value={v}>{v.replaceAll("_", " ")}</option>)}
            </select></label>}
        </div>
      )}
      {!!expedientes?.length && !filas.length && <div className="aviso">Ningún expediente coincide con los filtros.</div>}
      {!!filas.length && (
        <table><thead><tr><th>Folio</th><th>Programa</th><th>Delegación</th><th>Trámite</th>{ESTADOS_VISIBLES && <th>Estado</th>}<th></th></tr></thead>
          <tbody>{juntarPorPersona(filas).map((grupo) => {
            const e = grupo[grupo.length - 1]; // la solicitud más reciente da el trámite y el estado
            return <tr key={e.id}><td>{grupo.map((x) => x.folio).join(" · ")}</td><td>{e.programa}</td><td>{e.delegacion}</td><td>{e.tramite}</td>{ESTADOS_VISIBLES && <td>{e.estado}</td>}
              <td>{grupo.length === 1 ? <Link href={`/expedientes/${e.id}`}>Ver expediente</Link>
                : grupo.map((x) => <span key={x.id}><Link href={`/expedientes/${x.id}`}>Ver {x.folio}</Link>{" "}</span>)}</td></tr>;
          })}</tbody></table>
      )}
    </div>
  );
}

export default function PaginaExpedientes() {
  return (
    <ProtegidaPorSesion permisos={["expedientes.ver_todos", "expedientes.ver_delegacion"]}>
      <Contenido />
    </ProtegidaPorSesion>
  );
}
