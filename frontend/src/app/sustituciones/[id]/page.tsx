"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Candidata = { solicitud_id: number; folio: string; nombre: string; orden: number; puntaje: number | null; monto: string; cabe: boolean };
type Contexto = {
  baja: { folio: string; nombre: string; motivo: string; monto_liberado: string; estado: string };
  convocatoria: { titulo: string; presupuesto_libre: string }; candidatas: Candidata[]; sugerida_id: number | null;
  sustituciones: { sustituta_folio: string; monto_aprobado: string; motivo: string; omitidas: { folio: string; motivo: string }[] }[];
};

// Mockup HU-35: «1 · Baja» (beneficiario, motivo, recurso liberado, estado) y «2 · Lista de espera» (orden, candidato,
// puntaje, Elegir) con «Reasignar recurso al candidato».
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const [c, setC] = useState<Contexto | null>(null);
  const [elegida, setElegida] = useState<number | null>(null);
  const [motivo, setMotivo] = useState("");
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { api.obtener<Contexto>(`/api/sustituciones/bajas/${id}`).then((r) => { setC(r); setElegida(r.sugerida_id); }).catch((e) => setMensaje(e.message)); }, [id]);
  async function reasignar() {
    try {
      const r = await api.enviarJson<Contexto>(`/api/sustituciones/bajas/${id}`, { candidata_id: elegida, motivo });
      setC(r); setElegida(r.sugerida_id); setMotivo("");
      setMensaje("Recurso reasignado: la candidata pasó a aprobada y recibirá su contrato.");
    } catch (e) { setMensaje((e as Error).message); }
  }
  if (!c) return <div className="sprint2-page"><Link href="/sustituciones">← Sustituciones</Link><p>{mensaje || "Cargando…"}</p></div>;
  const pideMotivo = elegida !== null && c.sugerida_id !== null && elegida !== c.sugerida_id;
  return <div className="sprint2-page">
    <Link href="/sustituciones">← Sustituciones</Link>
    <p className="eyebrow">HU-35 · Dirección de programa</p>
    <h1>Sustitución de beneficiario</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>1 · Baja</h2>
        <p><strong>Beneficiario:</strong> {c.baja.nombre} ({c.baja.folio})</p>
        <p><strong>Motivo de baja:</strong> {c.baja.motivo}</p>
        <p><strong>Recurso liberado:</strong> {dinero(c.baja.monto_liberado)}</p>
        <p className="nota">Presupuesto libre de la convocatoria: {dinero(c.convocatoria.presupuesto_libre)}</p>
        <span className="s2-etiqueta s2-error">Estado: {c.baja.estado}</span></section>
      <section className="tarjeta"><h2>2 · Lista de espera</h2>
        {!!c.sustituciones.length && <>{c.sustituciones.map((s) => <p key={s.sustituta_folio}>Sustituida por <strong>{s.sustituta_folio}</strong> con {dinero(s.monto_aprobado)}.
          {!!s.omitidas.length && <span className="nota"> Candidatas omitidas: {s.omitidas.map((o) => `${o.folio} (${o.motivo})`).join("; ")}.</span>}</p>)}
          {!c.candidatas.some((x) => x.cabe) && <p className="nota">Ya no alcanza el presupuesto libre para otra candidata.</p>}</>}
        {!c.candidatas.length ? <p className="s2-vacio">No hay candidatos en la lista de espera.</p> : !c.candidatas.some((x) => x.cabe) && c.sustituciones.length ? null : <>
          <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Orden</th><th>Candidato</th><th>Puntaje</th><th>Monto</th><th>Acción</th></tr></thead>
            <tbody>{c.candidatas.map((x) => <tr key={x.solicitud_id}><td>{x.orden}</td><td>{x.nombre} ({x.folio})</td><td>{x.puntaje ?? "—"}</td>
              <td>{dinero(x.monto)}{!x.cabe && <span className="nota"> · no cabe</span>}</td>
              <td><button type="button" className={`s2-boton ${elegida === x.solicitud_id ? "primario" : "secundario"}`} disabled={!x.cabe || !tiene("sustituciones.aplicar")}
                aria-pressed={elegida === x.solicitud_id} onClick={() => setElegida(x.solicitud_id)}>{elegida === x.solicitud_id ? "Elegida" : "Elegir"}</button></td></tr>)}</tbody></table></div>
          {elegida !== null && <label className="s2-campo">Decisión o acuerdo del Comité{pideMotivo ? " (no es la primera candidata que cabe)" : ""}<textarea rows={2} value={motivo} onChange={(e) => setMotivo(e.target.value)} /></label>}
          {tiene("sustituciones.aplicar") && <button className="s2-boton primario" type="button" disabled={elegida === null || !motivo.trim()} onClick={() => void reasignar()}>Reasignar recurso al candidato</button>}</>}
      </section>
    </div>
  </div>;
}
export default function PaginaSustitucion() { return <ProtegidaPorSesion permiso="sustituciones.ver"><Contenido /></ProtegidaPorSesion>; }
