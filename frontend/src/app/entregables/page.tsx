"use client";

import { Suspense, useCallback, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { ElegirSolicitud } from "@/compartido/ElegirSolicitud";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Entregable = { nombre: string; estado: "faltante" | "recibido" | "aceptado"; archivo_id: number | null };
type Datos = { folio: string; modalidad: number; modalidades: { numero: number; nombre: string }[];
  puede_adjuntar: boolean; entregables: Entregable[]; devolucion: string };
const ESTADOS = { faltante: "Faltante", recibido: "Recibido", aceptado: "Aceptado" };

/** HU-58 (mockup HU58 «Entregables de certificación»): modalidad, tabla de entregables y envío. */
function Entregables({ solicitudId }: { solicitudId: number }) {
  const [d, setD] = useState<Datos | null>(null);
  const [modalidad, setModalidad] = useState(0);
  const [pdf, setPdf] = useState<File | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [enviando, setEnviando] = useState(false);
  const ruta = `/api/solicitudes/${solicitudId}/entregables`;
  const cargar = useCallback(() => api.obtener<Datos>(ruta)
    .then((r) => { setD(r); setModalidad(r.modalidad); }).catch((e) => setMensaje((e as Error).message)), [ruta]);
  useEffect(() => { setD(null); setPdf(null); setMensaje(""); void cargar(); }, [cargar]);

  async function enviar() {
    if (!pdf) return setMensaje("Adjunta el entregable en PDF.");
    const form = new FormData(); form.append("modalidad", String(modalidad)); form.append("archivo", pdf);
    setEnviando(true);
    try { await api.enviarFormulario(ruta, form); setPdf(null); await cargar(); setMensaje("Entregable enviado."); }
    catch (e) { setMensaje(e instanceof ErrorApi ? e.message : (e as Error).message); }
    finally { setEnviando(false); }
  }
  if (!d) return <p>{mensaje || "Cargando…"}</p>;
  return <>
    <p className="eyebrow">HU-58 · Programa: Manejo Forestal Sustentable · Rol: Beneficiario · Folio {d.folio}</p>
    <h1>Entregables de certificación</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {d.devolucion && <p className="s2-mensaje error">La Delegación devolvió tu entregable. {d.devolucion}</p>}
    <label className="s2-campo">Modalidad de apoyo
      <select value={modalidad} disabled={!d.puede_adjuntar} onChange={(e) => setModalidad(Number(e.target.value))}>
        {d.modalidades.map((m) => <option key={m.numero} value={m.numero}>{m.numero}. {m.nombre}</option>)}
      </select></label>
    <section className="tarjeta"><h2>Entregables de la modalidad (por confirmar)</h2>
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Entregable</th><th>Estado</th><th>Acción</th></tr></thead>
        <tbody>{d.entregables.map((e) => <tr key={e.nombre}>
          <td>{e.nombre}</td>
          <td><span className={`s2-etiqueta ${e.estado === "faltante" ? "s2-error" : "s2-exito"}`}>{ESTADOS[e.estado]}</span></td>
          <td>{e.archivo_id
            ? <a href={`/api/solicitudes/${solicitudId}/informe-final/archivos/${e.archivo_id}`} target="_blank" rel="noreferrer">Ver</a>
            : d.puede_adjuntar
              ? <label>Adjuntar (PDF) <input type="file" accept="application/pdf" onChange={(x) => setPdf(x.target.files?.[0] ?? null)} /></label>
              : "—"}</td>
        </tr>)}</tbody>
      </table></div>
    </section>
    {d.puede_adjuntar && <div className="acciones">
      <button type="button" className="s2-boton primario" disabled={enviando} onClick={() => void enviar()}>
        {enviando ? "Enviando…" : "Enviar entregables"}</button></div>}
    <p className="nota">Verifica: HU-58-CA-1 · HU-58-CA-2 · Servicios: SRV-04, SRV-07</p>
  </>;
}

export default function PaginaEntregables() {
  return <ProtegidaPorSesion permiso="solicitudes.gestionar_propias"><div className="sprint2-page"><Suspense fallback={<p>Cargando…</p>}>
    <ElegirSolicitud aplica={(s) => s.programa_clave === "manejo_forestal_sustentable" && s.estado_contrato === "firmado"}
      vacio="Los entregables se envían cuando tienes un contrato firmado de Manejo Forestal Sustentable.">
      {(s) => <Entregables key={s.id} solicitudId={s.id} />}
    </ElegirSolicitud>
  </Suspense></div></ProtegidaPorSesion>;
}
