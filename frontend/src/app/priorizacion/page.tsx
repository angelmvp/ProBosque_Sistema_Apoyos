"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { PantallaAccesoDenegado, ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { COLUMNA_CRITERIO, Propuesta, Puntajes } from "./tipos";

type Fila = { id: number; titulo: string; programa: string; datos_completos: boolean; factibles: number; con_puntaje: number; propuesta: string | null };

/** HU-13 como el mockup HU13: programa y convocatoria arriba, «Calcular prioridad» y tabla con un criterio por columna. */
function Contenido() {
  const { tiene } = useSesion();
  const gestiona = tiene("priorizacion.gestionar");
  const [filas, setFilas] = useState<Fila[] | null>(null);
  const [denegado, setDenegado] = useState(false);
  const [programa, setPrograma] = useState("");
  const [convocatoria, setConvocatoria] = useState<number | null>(null);
  const [p, setP] = useState<Puntajes | null>(null);
  const [propuesta, setPropuesta] = useState<Propuesta | null>(null);
  const [mensaje, setMensaje] = useState("");

  useEffect(() => {
    api.obtener<{ convocatorias: Fila[] }>("/api/priorizacion/convocatorias").then((r) => {
      setFilas(r.convocatorias);
      const pedida = Number(new URLSearchParams(window.location.search).get("convocatoria"));
      const inicial = r.convocatorias.find((c) => c.id === pedida) ?? r.convocatorias[0];
      if (inicial) { setPrograma(inicial.programa); setConvocatoria(inicial.id); }
    }).catch((e) => { if (e instanceof ErrorApi && e.estado === 403) setDenegado(true); else setFilas([]); });
  }, []);

  const cargar = useCallback(async () => {
    if (!convocatoria) { setP(null); setPropuesta(null); return; }
    try {
      setP(await api.obtener<Puntajes>(`/api/priorizacion/convocatorias/${convocatoria}/puntajes`));
      setPropuesta(await api.obtener<Propuesta>(`/api/priorizacion/convocatorias/${convocatoria}/propuesta`).catch(() => null));
    } catch (e) { setMensaje((e as Error).message); }
  }, [convocatoria]);
  useEffect(() => { void cargar(); }, [cargar]);

  async function calcular() {
    try { await api.accion(`/api/priorizacion/convocatorias/${convocatoria}/puntajes`); setMensaje("Puntajes calculados."); await cargar(); }
    catch (e) { setMensaje((e as Error).message); }
  }

  if (denegado) return <PantallaAccesoDenegado />;
  if (!filas) return <p>Cargando…</p>;
  const programas = [...new Set(filas.map((f) => f.programa))];
  const delPrograma = filas.filter((f) => f.programa === programa);
  const abierta = !propuesta || propuesta.estado === "propuesta";
  const enPropuesta = (id: number) => propuesta?.items.find((i) => i.solicitud_id === id);
  const ordenadas = p ? [...p.puntajes].sort((x, y) => (enPropuesta(x.solicitud_id)?.posicion ?? 999) - (enPropuesta(y.solicitud_id)?.posicion ?? 999)
    || (y.puntaje?.total ?? -1) - (x.puntaje?.total ?? -1)) : [];
  const criterios = ordenadas.find((s) => s.puntaje)?.puntaje?.detalle ?? [];
  const estado = (id: number) => {
    const i = enPropuesta(id);
    if (!i) return <span className="s2-etiqueta">Sin priorizar</span>;
    return i.resultado_propuesto === "asignada" ? <span className="s2-etiqueta s2-exito">Priorizada</span> : <span className="s2-etiqueta s2-aviso">En espera</span>;
  };

  return <div className="sprint2-page s2-dictamen-ancha">
    <div className="s2-titulo-paso">
      <div><p className="eyebrow">HU-13 / HU-14 · Rol: Dirección de Restauración</p><h1>Puntaje y priorización de solicitudes</h1></div>
      {gestiona && abierta && p && p.puntajes.length > 0 && <button className="s2-boton primario" onClick={calcular}>
        {p.puntajes.some((s) => s.puntaje) ? "Recalcular prioridad" : "Calcular prioridad"}</button>}
    </div>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {!filas.length ? <p className="s2-vacio">Todavía no hay solicitudes factibles en ninguna convocatoria.</p> : <>
      <div className="s2-rejilla s2-selectores">
        <label className="s2-campo">Programa
          <select value={programa} onChange={(e) => { setPrograma(e.target.value); setConvocatoria(filas.find((f) => f.programa === e.target.value)?.id ?? null); setMensaje(""); }}>
            {programas.map((x) => <option key={x}>{x}</option>)}</select></label>
        <label className="s2-campo">Convocatoria
          <select value={convocatoria ?? ""} onChange={(e) => { setConvocatoria(Number(e.target.value)); setMensaje(""); }}>
            {delPrograma.map((f) => <option key={f.id} value={f.id}>{f.titulo}</option>)}</select></label>
      </div>
      {p && <section className="tarjeta">
        {!p.puntajes.length ? <p className="s2-vacio">No hay solicitudes factibles.</p> :
          <div className="s2-tabla-contenedor"><table className="s2-tabla">
            <thead><tr><th>Orden</th><th>Folio / solicitante</th>
              {criterios.map((c) => <th key={c.clave} title={c.criterio}>{COLUMNA_CRITERIO[c.clave] ?? c.criterio}<br /><span className="nota">máx. {c.maximo}</span></th>)}
              <th>Puntaje total</th><th>Estado</th></tr></thead>
            <tbody>{ordenadas.map((s, n) => <tr key={s.solicitud_id}>
              <td>{enPropuesta(s.solicitud_id)?.posicion ?? (s.puntaje ? n + 1 : "—")}</td>
              <td>{s.folio}<br /><span className="nota">{s.nombre}</span></td>
              {criterios.map((c) => {
                const d = s.puntaje?.detalle.find((x) => x.clave === c.clave);
                return <td key={c.clave} title={d ? `${d.dato} · ${d.origen}` : ""}>{d ? d.puntos : "—"}</td>;
              })}
              <td><strong>{s.puntaje ? s.puntaje.total : "Sin calcular"}</strong>{s.puntaje?.congelado && " 🔒"}</td>
              <td>{estado(s.solicitud_id)}</td></tr>)}</tbody></table></div>}
      </section>}
      {p && <p className="s2-nota-mockup">Los criterios y sus pesos son valores de referencia. {p.nota}</p>}
      {p && convocatoria && p.puntajes.some((s) => s.puntaje) && <div className="acciones s2-acciones-derecha">
        <Link className="s2-boton primario" href={`/priorizacion/${convocatoria}`}>Lista de prelación y corte por presupuesto →</Link></div>}
    </>}
  </div>;
}
export default function PaginaPriorizacion() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
