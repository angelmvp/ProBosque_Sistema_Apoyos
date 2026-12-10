"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Visita = {
  id: number; folio: string | null; municipio: string; programa: string; predio: string; fecha_programada: string;
  tecnico: string; estado: "programada" | "realizada" | "no_realizada"; causa_no_realizada: string;
  diagnostico: { cobertura?: string; accesibilidad?: string; observaciones?: string };
  evidencias: { id: number; url: string }[]; cerrada_en: string | null;
  opciones: { cobertura: string[]; accesibilidad: string[] };
};

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [visita, setVisita] = useState<Visita | null>(null);
  const [dx, setDx] = useState({ cobertura: "", accesibilidad: "", observaciones: "" });
  const [causa, setCausa] = useState("");
  const [foto, setFoto] = useState<File | null>(null);
  const [mensaje, setMensaje] = useState("");
  const aplicar = (v: Visita) => { setVisita(v); setDx({ cobertura: v.diagnostico.cobertura ?? "", accesibilidad: v.diagnostico.accesibilidad ?? "", observaciones: v.diagnostico.observaciones ?? "" }); };
  useEffect(() => { api.obtener<Visita>(`/api/visitas/${id}`).then(aplicar).catch((e) => setMensaje(e.message)); }, [id]);
  async function intentar(accion: () => Promise<Visita>, ok: string) {
    try { aplicar(await accion()); setMensaje(ok); } catch (e) { setMensaje((e as Error).message); }
  }
  if (!visita) return <div className="sprint2-page"><p>{mensaje || "Cargando visita…"}</p></div>;
  const abierta = visita.estado === "programada";
  return <div className="sprint2-page">
    <Link href="/visitas">← Visitas</Link>
    <p className="eyebrow">HU-09 · Diagnóstico del predio</p>
    <h1>Folio {visita.folio} · {visita.municipio}</h1>
    <p className="nota">{visita.programa} · En cola desde {new Date(visita.fecha_programada + "T12:00:00").toLocaleDateString("es-MX")} · Técnico: {visita.tecnico} · <strong>{({ programada: "En cola", realizada: "Realizada", no_realizada: "No realizada" })[visita.estado]}</strong></p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {visita.estado === "no_realizada" && <p className="s2-mensaje error">No se realizó: {visita.causa_no_realizada}. La solicitud regresó sola a la cola de visitas con una nueva asignación.</p>}
    <form className="formulario" onSubmit={(e: FormEvent) => { e.preventDefault(); intentar(() => api.enviarJson<Visita>(`/api/visitas/${id}/diagnostico`, dx, "PUT"), "Diagnóstico guardado."); }}>
      <label>Condición de la cobertura forestal
        <select disabled={!abierta} value={dx.cobertura} onChange={(e) => setDx({ ...dx, cobertura: e.target.value })}>
          <option value="">Selecciona</option>{visita.opciones.cobertura.map((o) => <option key={o}>{o}</option>)}</select></label>
      <label>Accesibilidad al predio
        <select disabled={!abierta} value={dx.accesibilidad} onChange={(e) => setDx({ ...dx, accesibilidad: e.target.value })}>
          <option value="">Selecciona</option>{visita.opciones.accesibilidad.map((o) => <option key={o}>{o}</option>)}</select></label>
      <label>Observaciones de la visita
        <textarea disabled={!abierta} rows={4} value={dx.observaciones} onChange={(e) => setDx({ ...dx, observaciones: e.target.value })} /></label>
      {abierta && <button className="s2-boton secundario" type="submit">Guardar borrador</button>}
    </form>
    <section className="tarjeta"><h2>Evidencia fotográfica</h2>
      {visita.evidencias.length ? <ul>{visita.evidencias.map((ev, i) => <li key={ev.id}><a href={ev.url} target="_blank" rel="noreferrer">Evidencia {i + 1}</a></li>)}</ul> : <p className="nota">Sin evidencias.</p>}
      {abierta && <div className="acciones">
        <input type="file" accept=".jpg,.jpeg,.png,.pdf" aria-label="Evidencia" onChange={(e) => setFoto(e.target.files?.[0] ?? null)} />
        <button className="s2-boton secundario" type="button" disabled={!foto} onClick={() => {
          const f = new FormData(); f.append("archivo", foto!);
          intentar(() => api.enviarFormulario<Visita>(`/api/visitas/${id}/evidencias`, f), "Evidencia agregada.");
        }}>Adjuntar</button></div>}
    </section>
    {abierta && <>
      <div className="acciones"><button className="s2-boton primario" onClick={() => intentar(() => api.accion<Visita>(`/api/visitas/${id}/cerrar`), "Visita cerrada: el diagnóstico quedó en el expediente.")}>Cerrar visita</button></div>
      <section className="tarjeta"><h2>La visita no se realizó</h2>
        <label>Causa<textarea rows={2} value={causa} onChange={(e) => setCausa(e.target.value)} /></label>
        <button className="s2-boton secundario" onClick={() => intentar(() => api.enviarJson<Visita>(`/api/visitas/${id}/no-realizada`, { causa }), "Causa registrada; la solicitud regresó a la cola de visitas.")}>Registrar no realizada</button></section>
    </>}
    {visita.cerrada_en && <p className="nota">Cerrada el {new Date(visita.cerrada_en).toLocaleString("es-MX")}.</p>}
  </div>;
}
export default function PaginaVisita() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
