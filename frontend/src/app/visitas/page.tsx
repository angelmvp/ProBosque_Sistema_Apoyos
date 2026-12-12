"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

// HU-09 · Corrección del profesor: la visita ya no se programa a mano. Con el folio, la solicitud
// entra sola a una cola FIFO (orden de folio) y se asigna a la persona técnica menos cargada.
type Estado = "programada" | "realizada" | "no_realizada";
// «Realizada · falta polígono» no es un estado de la visita: es una visita realizada cuyo polígono (HU-10)
// todavía no se captura. Se muestra y se filtra aparte para que el técnico vea qué le falta.
type EstadoCola = Estado | "falta_poligono" | "poligono_devuelto";
type Visita = { id: number; solicitud_id: number; folio: string | null; municipio: string; predio: string; fecha_programada: string;
  tecnico_id: number; tecnico: string; estado: Estado; lugar_en_cola: number | null; poligono_registrado: boolean; poligono_devuelto: boolean };
type Tecnico = { id: number; nombre: string };
const CLASES: Record<EstadoCola, string> = { programada: "s2-aviso", falta_poligono: "s2-aviso", poligono_devuelto: "s2-error", realizada: "s2-exito", no_realizada: "s2-error" };
const ETIQUETAS: Record<EstadoCola, string> = { programada: "En cola", falta_poligono: "Realizada · falta polígono", poligono_devuelto: "Polígono devuelto", realizada: "Realizada", no_realizada: "No realizada" };
// HU-10.5: si la Delegación devolvió el polígono, el técnico lo ve en su cola para corregirlo.
const estadoCola = (v: Visita): EstadoCola => (v.estado === "realizada" && !v.poligono_registrado ? "falta_poligono"
  : v.estado === "realizada" && v.poligono_devuelto ? "poligono_devuelto" : v.estado);

function Contenido() {
  const { tiene } = useSesion();
  const [visitas, setVisitas] = useState<Visita[]>([]);
  const [tecnicos, setTecnicos] = useState<Tecnico[]>([]);
  const [filtro, setFiltro] = useState({ estado: "", tecnico_id: "" });
  const [mensaje, setMensaje] = useState("");
  const cargar = () => api.obtener<Visita[]>("/api/visitas").then(setVisitas).catch((e) => setMensaje(e.message));
  useEffect(() => {
    cargar();
    api.obtener<Tecnico[]>("/api/visitas/tecnicos").then(setTecnicos).catch(() => setTecnicos([]));
  }, []);
  // Supuesto del equipo (para destrabar): si el técnico falta, la visita pasa a otro técnico disponible.
  async function reasignar(v: Visita) {
    try {
      const r = await api.accion<{ reasignada: boolean; visita: Visita }>(`/api/visitas/${v.id}/reasignar`);
      setMensaje(r.reasignada ? `Visita ${v.folio} reasignada a ${r.visita.tecnico}.`
        : `No hay otro técnico disponible: la visita ${v.folio} sigue en cola con ${v.tecnico}.`);
      cargar();
    } catch (e) { setMensaje((e as Error).message); }
  }
  const filas = visitas.filter((v) => (!filtro.estado || estadoCola(v) === filtro.estado)
    && (!filtro.tecnico_id || v.tecnico_id === Number(filtro.tecnico_id)));
  return <div className="sprint2-page">
    <p className="eyebrow">HU-09 · Visitas técnicas</p>
    <h1>Cola de visitas de campo</h1>
    <p className="nota">Las solicitudes entran a la cola al generarse su folio y se atienden en ese orden. El técnico se asigna automáticamente.</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <div className="s2-filtros-recepcion">
      <label className="s2-campo"><span>Estado</span>
        <select value={filtro.estado} onChange={(e) => setFiltro({ ...filtro, estado: e.target.value })}>
          <option value="">Todos</option>
          {(Object.keys(ETIQUETAS) as EstadoCola[]).map((clave) => <option key={clave} value={clave}>{ETIQUETAS[clave]}</option>)}
        </select></label>
      <label className="s2-campo"><span>Técnico asignado</span>
        <select value={filtro.tecnico_id} onChange={(e) => setFiltro({ ...filtro, tecnico_id: e.target.value })}>
          <option value="">Todos</option>
          {tecnicos.map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}
        </select></label>
    </div>
    {!filas.length ? <p className="s2-vacio">{visitas.length ? "Ninguna visita coincide con los filtros." : "No hay solicitudes con folio en la cola."}</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Lugar</th><th>Folio / predio</th><th>Ingreso a la cola</th><th>Técnico asignado</th><th>Estado</th><th></th></tr></thead>
        <tbody>{filas.map((v) => <tr key={v.id}>
          <td>{v.lugar_en_cola ?? "—"}</td>
          <td>{v.folio} · {v.municipio}{v.predio ? ` · ${v.predio}` : ""}</td>
          <td>{new Date(v.fecha_programada + "T12:00:00").toLocaleDateString("es-MX")}</td>
          <td>{v.tecnico}</td>
          <td><span className={`s2-etiqueta ${CLASES[estadoCola(v)]}`}>{ETIQUETAS[estadoCola(v)]}</span></td>
          <td><Link className="s2-enlace" href={`/visitas/${v.id}`}>Abrir</Link>
            {tiene("poligonos.capturar") && estadoCola(v) === "falta_poligono" &&
              <> · <Link className="s2-enlace" href={`/poligonos/${v.solicitud_id}`}>Levantar polígono</Link></>}
            {tiene("poligonos.capturar") && estadoCola(v) === "poligono_devuelto" &&
              <> · <Link className="s2-enlace" href={`/poligonos/${v.solicitud_id}`}>Corregir polígono</Link></>}
            {tiene("visitas.programar") && v.estado === "programada" &&
              <> · <button type="button" className="s2-enlace" onClick={() => void reasignar(v)}>Reasignar</button></>}</td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaVisitas() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
