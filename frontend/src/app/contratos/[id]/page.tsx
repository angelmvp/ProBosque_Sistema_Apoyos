"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Contrato = { id: number; folio: string; programa: string; nombre: string; estado: string; estado_solicitud: string;
  superficie_ha: string; monto_total: string; actividades: string; observaciones_juridico: string; fecha_limite_firma: string | null;
  dias_habiles_restantes: number | null; fecha_fin: string | null; motivo_rechazo_firma: string; tiene_archivo: boolean; tiene_firmado: boolean };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const [c, setC] = useState<Contrato | null>(null);
  const [actividades, setActividades] = useState("");
  const [texto, setTexto] = useState("");
  const [mensaje, setMensaje] = useState("");
  const aplicar = (x: Contrato) => { setC(x); setActividades(x.actividades); };
  useEffect(() => { api.obtener<Contrato>(`/api/contratos/${id}`).then(aplicar).catch((e) => setMensaje(e.message)); }, [id]);
  async function llamar(ruta: string, cuerpo: unknown, ok: string, metodo = "POST") {
    try { aplicar(await api.enviarJson<Contrato>(`/api/contratos/${id}${ruta}`, cuerpo, metodo)); setMensaje(ok); setTexto(""); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!c) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const editable = c.estado === "borrador" || c.estado === "observado";
  return <div className="sprint2-page">
    <Link href="/contratos">← Contratos</Link>
    <p className="eyebrow">HU-17 · HU-18</p>
    <h1>Contrato {c.folio}</h1>
    <p className="nota">{c.programa} · {c.nombre} · Superficie {c.superficie_ha} ha · Monto aprobado {dinero(c.monto_total)} · Estado: <strong>{c.estado.replace("_", " ")}</strong></p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {c.observaciones_juridico && <div className="s2-mensaje error">Observaciones de Jurídica: {c.observaciones_juridico}</div>}
    {c.motivo_rechazo_firma && <div className="s2-mensaje error">Firma rechazada: {c.motivo_rechazo_firma}</div>}
    <section className="tarjeta"><h2>Actividades</h2>
      {editable && tiene("contratos.elaborar") ? <>
        <textarea rows={4} value={actividades} onChange={(e) => setActividades(e.target.value)} />
        <div className="acciones">
          <button className="s2-boton secundario" onClick={() => void llamar("", { actividades }, "Actividades guardadas.", "PUT")}>Guardar</button>
          <button className="s2-boton primario" onClick={() => void llamar("/enviar", undefined, "Contrato enviado a revisión jurídica.")}>Enviar a revisión jurídica</button>
        </div></> : <p>{c.actividades}</p>}
    </section>
    {c.estado === "en_revision" && tiene("contratos.revisar") && <section className="tarjeta"><h2>Revisión jurídica</h2>
      <label>Observaciones (obligatorias para observar)<textarea rows={3} value={texto} onChange={(e) => setTexto(e.target.value)} /></label>
      <div className="acciones">
        <button className="s2-boton primario" onClick={() => void llamar("/liberar", undefined, "Contrato liberado: la beneficiaria ya puede firmarlo.")}>Liberar para firma</button>
        <button className="s2-boton secundario" onClick={() => void llamar("/observar", { observaciones: texto }, "Contrato observado.")}>Observar</button>
      </div></section>}
    {(c.estado === "liberado" || c.estado === "firma_cargada") && <p className="nota">Fecha límite de firma: {fechaCorta(c.fecha_limite_firma)}
      {c.dias_habiles_restantes !== null && ` (${c.dias_habiles_restantes} días hábiles restantes)`}</p>}
    {c.estado === "firma_cargada" && tiene("contratos.validar_firma") && <section className="tarjeta"><h2>Validar el contrato firmado</h2>
      <VisorPdf ruta={`/api/contratos/${id}/archivo-firmado`} titulo="Contrato firmado" nombreDescarga={`contrato-firmado-${c.folio}.pdf`} alto="45vh" />
      <label>Motivo (obligatorio para rechazar)<input value={texto} onChange={(e) => setTexto(e.target.value)} /></label>
      <div className="acciones">
        <button className="s2-boton primario" onClick={() => void llamar("/validar-firma", { aceptar: true }, "Firma validada: la solicitud queda contratada.")}>Aceptar firma</button>
        <button className="s2-boton secundario" onClick={() => void llamar("/validar-firma", { aceptar: false, motivo: texto }, "Firma rechazada.")}>Rechazar</button>
      </div></section>}
    {c.estado === "firmado" && <p className="nota">Contrato firmado. Vigencia hasta {fechaCorta(c.fecha_fin)}.</p>}
    {c.tiene_archivo && <section className="tarjeta"><h2>Contrato (PDF)</h2>
      <VisorPdf ruta={`/api/contratos/${id}/archivo`} titulo="Contrato" nombreDescarga={`contrato-${c.folio}.pdf`} alto="45vh" /></section>}
  </div>;
}
export default function PaginaContrato() { return <ProtegidaPorSesion permiso="contratos.ver"><Contenido /></ProtegidaPorSesion>; }
