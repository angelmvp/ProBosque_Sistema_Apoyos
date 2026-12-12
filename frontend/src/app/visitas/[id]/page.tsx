"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { RanurasFotos } from "@/compartido/RanurasFotos";

type Visita = {
  id: number; solicitud_id: number; folio: string | null; municipio: string; programa: string; predio: string; fecha_programada: string;
  tecnico: string; estado: "programada" | "realizada" | "no_realizada"; causa_no_realizada: string;
  diagnostico: { cobertura?: string; accesibilidad?: string; observaciones?: string };
  evidencias: { id: number; url: string }[]; cerrada_en: string | null;
  opciones: { cobertura: string[]; accesibilidad: string[] };
};

const MAX_EVIDENCIAS = 3; // pedido del equipo: a lo más 3 evidencias por visita
const ESTADOS = { programada: "En cola", realizada: "Realizada", no_realizada: "No realizada" };

// Pantalla según el mockup HU09b (MK-09-2): formulario técnico y cierre de visita.
// Sin fecha de visita (cola FIFO, corrección del profesor) y con «No se realizó la visita por» (pedido del equipo).
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [visita, setVisita] = useState<Visita | null>(null);
  const [dx, setDx] = useState({ cobertura: "", accesibilidad: "", observaciones: "" });
  const [causa, setCausa] = useState("");
  const [noRealizada, setNoRealizada] = useState(false);
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState(false);
  const aplicar = (v: Visita) => { setVisita(v); setDx({ cobertura: v.diagnostico.cobertura ?? "", accesibilidad: v.diagnostico.accesibilidad ?? "", observaciones: v.diagnostico.observaciones ?? "" }); };
  useEffect(() => { api.obtener<Visita>(`/api/visitas/${id}`).then(aplicar).catch((e) => { setError(true); setMensaje(e.message); }); }, [id]);
  // conservarFormulario: al adjuntar evidencia no se toca lo que el técnico lleva capturado y aún no guarda.
  async function intentar(accion: () => Promise<Visita>, ok: string, conservarFormulario = false) {
    try {
      const v = await accion();
      if (conservarFormulario) setVisita(v); else aplicar(v);
      setError(false); setMensaje(ok);
    } catch (e) { setError(true); setMensaje((e as Error).message); }
  }
  if (!visita) return <div className="sprint2-page"><p>{mensaje || "Cargando visita…"}</p></div>;
  const abierta = visita.estado === "programada";
  const guardarBorrador = () => intentar(() => api.enviarJson<Visita>(`/api/visitas/${id}/diagnostico`, dx, "PUT"), "Diagnóstico guardado.");
  // Ranuras de fotos como HU-20 (pedido del equipo): cada foto que se agrega se sube al momento; × la borra.
  const adjuntar = async (archivos: File[], sobrantes: number) => {
    for (const archivo of archivos) {
      const f = new FormData(); f.append("archivo", archivo);
      await intentar(() => api.enviarFormulario<Visita>(`/api/visitas/${id}/evidencias`, f),
        archivos.length > 1 ? "Evidencias agregadas." : "Evidencia agregada.", true);
    }
    if (sobrantes) { setError(true); setMensaje(`Solo caben ${MAX_EVIDENCIAS} evidencias; las demás no se tomaron.`); }
  };
  const borrarEvidencia = (indice: number) => {
    const evidencia = visita?.evidencias[indice];
    if (!evidencia || !window.confirm(`¿Borrar la evidencia ${indice + 1}?`)) return;
    intentar(() => api.accion<Visita>(`/api/visitas/${id}/evidencias/${evidencia.id}`, "DELETE"), "Evidencia borrada.", true);
  };
  // Cerrar visita guarda primero lo capturado, para no depender de «Guardar borrador».
  const cerrarVisita = () => intentar(async () => {
    await api.enviarJson<Visita>(`/api/visitas/${id}/diagnostico`, dx, "PUT");
    return api.accion<Visita>(`/api/visitas/${id}/cerrar`);
  }, "Visita cerrada: el diagnóstico quedó en el expediente.");
  return <div className="sprint2-page">
    <Link href="/visitas">← Cola de visitas</Link>
    <p className="eyebrow">HU-09 · MK-09-2 · Técnico de campo · Folio {visita.folio}</p>
    <h1>Diagnóstico del predio</h1>
    <p className="nota">{visita.programa} · {visita.municipio}{visita.predio && <> · {visita.predio}</>} · Técnico: {visita.tecnico} · <strong>{ESTADOS[visita.estado]}</strong></p>
    {mensaje && <p className={`s2-mensaje${error ? " error" : ""}`} role="status">{mensaje}</p>}
    {visita.estado === "no_realizada" && <p className="s2-mensaje error">No se realizó la visita por: {visita.causa_no_realizada}. La solicitud regresó sola a la cola de visitas con una nueva asignación.</p>}

    <div className="s2-visita-columnas">
      <section className="tarjeta"><h2>Formulario técnico</h2>
        <label className="s2-campo">Condición de la cobertura forestal
          <select disabled={!abierta} value={dx.cobertura} onChange={(e) => setDx({ ...dx, cobertura: e.target.value })}>
            <option value="">Selecciona</option>{visita.opciones.cobertura.map((o) => <option key={o}>{o}</option>)}</select></label>
        <label className="s2-campo">Accesibilidad al predio
          <select disabled={!abierta} value={dx.accesibilidad} onChange={(e) => setDx({ ...dx, accesibilidad: e.target.value })}>
            <option value="">Selecciona</option>{visita.opciones.accesibilidad.map((o) => <option key={o}>{o}</option>)}</select></label>
        <label className="s2-campo">Observaciones de la visita
          <textarea disabled={!abierta} value={dx.observaciones} onChange={(e) => setDx({ ...dx, observaciones: e.target.value })} /></label>
      </section>

      <section className="tarjeta"><h2>Cierre de visita</h2>
        <div className="s2-campo">Evidencia fotográfica <span className="s2-nota">({visita.evidencias.length} de {MAX_EVIDENCIAS}, JPG o PNG)</span>
          {!abierta && !visita.evidencias.length ? <p className="s2-nota">Sin evidencias.</p> :
            <RanurasFotos maximo={MAX_EVIDENCIAS} enlazar
              fotos={visita.evidencias.map((ev, i) => ({ clave: ev.id, nombre: `Evidencia ${i + 1}`, src: ev.url }))}
              alAgregar={abierta ? (archivos, sobrantes) => void adjuntar(archivos, sobrantes) : undefined}
              alQuitar={abierta ? borrarEvidencia : undefined} />}
        </div>
        {visita.cerrada_en && <p className="s2-nota">Cerrada el {new Date(visita.cerrada_en).toLocaleString("es-MX")}.</p>}
        {visita.estado === "realizada" && <div className="acciones s2-acciones-cierre">
          <Link className="s2-boton primario" href={`/poligonos/${visita.solicitud_id}`}>Levantar el polígono</Link>
        </div>}
        {abierta && <div className="acciones s2-acciones-cierre">
          <button className="s2-boton secundario" type="button" onClick={guardarBorrador}>Guardar borrador</button>
          <button className="s2-boton primario" type="button" onClick={cerrarVisita}>Cerrar visita</button>
        </div>}
      </section>
    </div>

    {abierta && !noRealizada && <div className="acciones s2-visita-no-realizada">
      <button className="s2-boton secundario" type="button" aria-expanded={false} onClick={() => setNoRealizada(true)}>No se realizó la visita</button>
    </div>}
    {abierta && noRealizada && <section className="tarjeta s2-visita-no-realizada"><h2>No se realizó la visita</h2>
      <label className="s2-campo">No se realizó la visita por
        <textarea rows={2} autoFocus value={causa} onChange={(e) => setCausa(e.target.value)} /></label>
      <div className="acciones">
        <button className="s2-boton secundario" type="button" onClick={() => { setNoRealizada(false); setCausa(""); }}>Cancelar</button>
        <button className="s2-boton primario" type="button" disabled={!causa.trim()} onClick={() => intentar(() => api.enviarJson<Visita>(`/api/visitas/${id}/no-realizada`, { causa }), "Causa registrada; la solicitud regresó a la cola de visitas.")}>Registrar no realizada</button>
      </div></section>}
  </div>;
}
export default function PaginaVisita() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
