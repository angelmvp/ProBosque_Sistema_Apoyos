"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { useFiltroProgramas } from "@/compartido/programas";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { solicitud_id: number; folio: string; nombre: string; programa: string; ejercicio: number; estatus: "activo" | "concluido"; monto: string };
type Historial = { folio: string; programa: string; ejercicio: number; estatus: string;
  pagos: { fecha: string; monto: string; medio: string }[]; cierre: string | null };

function Contenido() {
  const programas = useFiltroProgramas();
  const [q, setQ] = useState("");
  const [programa, setPrograma] = useState("");
  const [filas, setFilas] = useState<Fila[] | null>(null);
  const [historial, setHistorial] = useState<Historial | null>(null);
  const [mensaje, setMensaje] = useState("");

  const buscar = useCallback(() => {
    const p = new URLSearchParams({ q, programa });
    api.obtener<{ beneficiarias: Fila[] }>(`/api/cierre/padron?${p}`).then((r) => setFilas(r.beneficiarias)).catch((e) => { setMensaje(e.message); setFilas([]); });
  }, [q, programa]);
  useEffect(() => { buscar(); }, [buscar]);

  async function ver(id: number) {
    try { setHistorial(await api.obtener<Historial>(`/api/cierre/padron/${id}/historial`)); } catch (e) { setMensaje((e as Error).message); }
  }

  return <div className="sprint2-page">
    <p className="eyebrow">HU-30 · Rol: Administración de programa</p>
    <h1>Padrón de personas beneficiarias</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <section className="tarjeta">
      <div className="s2-filtros">
        <label>Buscar por nombre o folio<input value={q} onChange={(e) => setQ(e.target.value)} /></label>
        <label>Programa<select value={programa} onChange={(e) => setPrograma(e.target.value)}>
          <option value="">Todos</option>{programas.map(([clave, nombre]) => <option key={clave} value={clave}>{nombre}</option>)}</select></label>
      </div>
      {!filas ? <p>Cargando…</p> : !filas.length ? <p className="s2-vacio">Ninguna persona beneficiaria coincide con la búsqueda.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla">
          <thead><tr><th>Beneficiario</th><th>Folio</th><th>Programa</th><th>Ejercicio</th><th>Estatus</th><th>Acción</th></tr></thead>
          <tbody>{filas.map((f) => <tr key={f.solicitud_id}><td>{f.nombre}</td><td>{f.folio}</td><td>{f.programa}</td><td>{f.ejercicio}</td>
            <td><span className={`s2-etiqueta ${f.estatus === "activo" ? "s2-exito" : "s2-neutro"}`}>{f.estatus === "activo" ? "Activo" : "Concluido"}</span></td>
            <td><button type="button" className="s2-enlace" onClick={() => ver(f.solicitud_id)}>Ver historial</button></td></tr>)}</tbody></table></div>}
    </section>
    {historial && <section className="tarjeta"><h2>Historial de la persona</h2>
      <p>Apoyo {historial.programa} · {historial.ejercicio} ({historial.folio})</p>
      <ul>{historial.pagos.map((p, n) => <li key={n}>Pago registrado · {fechaCorta(p.fecha)} · {dinero(p.monto)} ({p.medio})</li>)}
        {historial.cierre ? <li>Cierre de expediente · {fechaCorta(historial.cierre)}</li> : <li>Cierre de expediente · pendiente</li>}</ul></section>}
  </div>;
}
export default function PaginaPadron() { return <ProtegidaPorSesion permiso="cierre.ejecutar"><Contenido /></ProtegidaPorSesion>; }
