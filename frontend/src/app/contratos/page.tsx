"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Contrato = { id: number; folio: string; programa: string; nombre: string; estado: string; monto_total: string;
  fecha_limite_firma: string | null; estado_solicitud: string; motivo_rechazo_firma: string };
type SinContrato = { solicitud_id: number; folio: string; programa: string; nombre: string };
const ETIQUETA: Record<string, string> = { borrador: "Borrador", en_revision: "En revisión jurídica", observado: "Observado",
  liberado: "Liberado para firma", firma_cargada: "Firma cargada", firmado: "Firmado", vencido: "Vencido (baja)" };

function Contenido() {
  const { tiene } = useSesion();
  const [datos, setDatos] = useState<{ contratos: Contrato[]; sin_contrato: SinContrato[] } | null>(null);
  const [actividades, setActividades] = useState<Record<number, string>>({});
  const [mensaje, setMensaje] = useState("");
  const cargar = () => api.obtener<{ contratos: Contrato[]; sin_contrato: SinContrato[] }>("/api/contratos").then(setDatos).catch((e) => setMensaje(e.message));
  useEffect(() => { void cargar(); }, []);
  async function elaborar(solicitudId: number) {
    try { await api.enviarJson(`/api/contratos/solicitudes/${solicitudId}`, { actividades: actividades[solicitudId] ?? "" }); setMensaje("Contrato elaborado."); await cargar(); }
    catch (e) { setMensaje((e as Error).message); }
  }
  async function vencidos() {
    try { const r = await api.accion<{ bajas: unknown[] }>("/api/contratos/vencidos/procesar"); setMensaje(`Plazos procesados: ${r.bajas.length} baja(s).`); await cargar(); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!datos) return <p>{mensaje || "Cargando…"}</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-17 · HU-18 · Contratos</p>
    <h1>Contratos de apoyo</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {tiene("contratos.elaborar") && <section className="tarjeta"><h2>Aprobadas sin contrato</h2>
      {!datos.sin_contrato.length ? <p className="s2-vacio">No hay solicitudes aprobadas por contratar.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla">
          <thead><tr><th>Folio</th><th>Programa</th><th>Persona</th><th>Actividades del contrato</th><th></th></tr></thead>
          <tbody>{datos.sin_contrato.map((s) => <tr key={s.solicitud_id}><td>{s.folio}</td><td>{s.programa}</td><td>{s.nombre}</td>
            <td><input value={actividades[s.solicitud_id] ?? ""} placeholder="Actividades que se comprometen"
              onChange={(e) => setActividades({ ...actividades, [s.solicitud_id]: e.target.value })} /></td>
            <td><button className="s2-boton secundario" onClick={() => void elaborar(s.solicitud_id)}>Elaborar contrato</button></td></tr>)}</tbody></table></div>}
    </section>}
    <section className="tarjeta"><h2>Contratos</h2>
      {tiene("contratos.validar_firma") && <div className="acciones"><button className="s2-boton secundario" onClick={() => void vencidos()}>Procesar plazos de firma vencidos</button></div>}
      {!datos.contratos.length ? <p className="s2-vacio">Todavía no hay contratos.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla">
          <thead><tr><th>Folio</th><th>Programa</th><th>Persona</th><th>Monto</th><th>Estado</th><th>Límite de firma</th><th></th></tr></thead>
          <tbody>{datos.contratos.map((c) => <tr key={c.id}><td>{c.folio}</td><td>{c.programa}</td><td>{c.nombre}</td><td>{dinero(c.monto_total)}</td>
            <td>{c.estado === "liberado" && c.motivo_rechazo_firma
              ? <span className="s2-etiqueta s2-error" title={`Motivo: ${c.motivo_rechazo_firma}`}>Firma rechazada · la persona beneficiaria debe corregirla</span>
              : <span className="s2-etiqueta s2-neutro">{ETIQUETA[c.estado] ?? c.estado}</span>}</td><td>{fechaCorta(c.fecha_limite_firma)}</td>
            <td><Link className="s2-enlace" href={`/contratos/${c.id}`}>Abrir</Link></td></tr>)}</tbody></table></div>}
    </section>
  </div>;
}
export default function PaginaContratos() { return <ProtegidaPorSesion permiso="contratos.ver"><Contenido /></ProtegidaPorSesion>; }
