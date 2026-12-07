"use client";

import Link from "next/link";
import { FormEvent, useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Visita = { id: number; folio: string | null; municipio: string; predio: string; fecha_programada: string;
  tecnico: string; estado: "programada" | "realizada" | "no_realizada" };
type Programables = { solicitudes: { solicitud_id: number; folio: string; municipio: string; predio: string }[];
  tecnicos: { id: number; nombre: string }[] };
const CLASES = { programada: "s2-aviso", realizada: "s2-exito", no_realizada: "s2-error" };

function Contenido() {
  const [visitas, setVisitas] = useState<Visita[]>([]);
  const [prog, setProg] = useState<Programables | null>(null);
  const [form, setForm] = useState({ solicitud_id: "", tecnico_id: "", fecha: "" });
  const [mensaje, setMensaje] = useState("");
  const cargar = () => {
    api.obtener<Visita[]>("/api/visitas").then(setVisitas).catch((e) => setMensaje(e.message));
    api.obtener<Programables>("/api/visitas/programables").then(setProg).catch(() => setProg(null));
  };
  useEffect(() => { cargar(); }, []);
  async function programar(evento: FormEvent) {
    evento.preventDefault();
    try {
      await api.enviarJson("/api/visitas", { solicitud_id: Number(form.solicitud_id), tecnico_id: Number(form.tecnico_id), fecha: form.fecha });
      setMensaje("Visita programada y persona solicitante notificada."); setForm({ solicitud_id: "", tecnico_id: "", fecha: "" }); cargar();
    } catch (e) { setMensaje((e as Error).message); }
  }
  return <div className="sprint2-page">
    <p className="eyebrow">HU-09 · Visitas técnicas</p>
    <h1>Programación de visitas de campo</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {prog && <form className="s2-filtros-recepcion" onSubmit={programar}>
      <label className="s2-campo"><span>Folio / predio</span>
        <select required value={form.solicitud_id} onChange={(e) => setForm({ ...form, solicitud_id: e.target.value })}>
          <option value="">Selecciona</option>
          {prog.solicitudes.map((s) => <option key={s.solicitud_id} value={s.solicitud_id}>{s.folio} · {s.municipio}{s.predio ? ` · ${s.predio}` : ""}</option>)}
        </select></label>
      <label className="s2-campo"><span>Técnico asignado</span>
        <select required value={form.tecnico_id} onChange={(e) => setForm({ ...form, tecnico_id: e.target.value })}>
          <option value="">Selecciona</option>
          {prog.tecnicos.map((t) => <option key={t.id} value={t.id}>{t.nombre}</option>)}
        </select></label>
      <label className="s2-campo"><span>Fecha de visita</span>
        <input required type="date" value={form.fecha} onChange={(e) => setForm({ ...form, fecha: e.target.value })} /></label>
      <button className="s2-boton primario" type="submit">Programar y notificar</button>
    </form>}
    {!visitas.length ? <p className="s2-vacio">No hay visitas registradas.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Fecha</th><th>Folio / predio</th><th>Técnico</th><th>Estado</th><th></th></tr></thead>
        <tbody>{visitas.map((v) => <tr key={v.id}>
          <td>{new Date(v.fecha_programada + "T12:00:00").toLocaleDateString("es-MX")}</td>
          <td>{v.folio} · {v.municipio}</td><td>{v.tecnico}</td>
          <td><span className={`s2-etiqueta ${CLASES[v.estado]}`}>{v.estado.replace("_", " ")}</span></td>
          <td><Link className="s2-enlace" href={`/visitas/${v.id}`}>Abrir</Link></td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaVisitas() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
