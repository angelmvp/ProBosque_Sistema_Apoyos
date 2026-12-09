"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Contrato = { id: number; estado: string; programa_clave: string; estado_solicitud: string; monto_total: string; superficie_ha: string;
  actividades: string; fecha_limite_firma: string | null; dias_habiles_restantes: number | null; fecha_fin: string | null; motivo_rechazo_firma: string };
type Informe = { extemporaneo: boolean; evidencias: number; entregado_en: string };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [c, setC] = useState<Contrato | null>(null);
  const [informe, setInforme] = useState<Informe | null>(null);
  const [mensaje, setMensaje] = useState("");
  const cargar = async () => {
    try {
      const contrato = await api.obtener<Contrato>(`/api/contratos/mio/${id}`);
      setC(contrato);
      if (contrato.programa_clave === "capturando_carbono") {
        setInforme(await api.obtener<Informe>(`/api/solicitudes/${id}/informe-final`).catch(() => null));
      }
    } catch (e) { setMensaje(e instanceof ErrorApi ? e.message : "No se pudo cargar el contrato."); }
  };
  useEffect(() => { void cargar(); }, [id]);
  async function subirFirmado(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const archivo = (evento.currentTarget.elements.namedItem("archivo") as HTMLInputElement).files?.[0];
    if (!archivo || !c) return setMensaje("Elige el contrato firmado en PDF.");
    const form = new FormData(); form.append("archivo", archivo);
    try { await api.enviarFormulario(`/api/contratos/${c.id}/firmado`, form); setMensaje("Contrato firmado enviado: la Delegación lo validará."); await cargar(); }
    catch (e) { setMensaje((e as Error).message); }
  }
  async function entregarInforme(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const f = evento.currentTarget.elements;
    const doc = (f.namedItem("informe") as HTMLInputElement).files?.[0];
    const evid = (f.namedItem("evidencias") as HTMLInputElement).files;
    if (!doc || !evid?.length) return setMensaje("Adjunta el informe en PDF y al menos una evidencia.");
    const form = new FormData(); form.append("informe", doc);
    Array.from(evid).forEach((e) => form.append("evidencias", e));
    try { await api.enviarFormulario(`/api/solicitudes/${id}/informe-final`, form); setMensaje("Informe final entregado."); await cargar(); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!c) return <div className="sprint2-page"><Link href="/solicitudes">← Mis solicitudes</Link><p>{mensaje || "Cargando…"}</p></div>;
  return <div className="sprint2-page">
    <Link href="/solicitudes">← Mis solicitudes</Link>
    <p className="eyebrow">HU-18 · HU-20 · Persona beneficiaria</p>
    <h1>Mi contrato</h1>
    <p className="nota">Superficie {c.superficie_ha} ha · Monto {dinero(c.monto_total)} · Estado: <strong>{c.estado.replace("_", " ")}</strong></p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {c.motivo_rechazo_firma && <div className="s2-mensaje error">La Delegación rechazó tu firma: {c.motivo_rechazo_firma}</div>}
    <section className="tarjeta"><h2>Contrato para firma</h2>
      <p>{c.actividades}</p>
      <VisorPdf ruta={`/api/contratos/mio/${id}/archivo`} titulo="Contrato" nombreDescarga="contrato.pdf" alto="45vh" />
      {c.estado === "liberado" && <><p className="nota">Descárgalo, fírmalo y súbelo en PDF antes del {fechaCorta(c.fecha_limite_firma)}
        {c.dias_habiles_restantes !== null && ` (${c.dias_habiles_restantes} días hábiles)`}. Si no lo haces, se dará de baja tu apoyo.</p>
        <form className="formulario" onSubmit={subirFirmado}><label>Contrato firmado (PDF)<input name="archivo" type="file" accept="application/pdf" /></label>
          <button className="s2-boton primario" type="submit">Enviar contrato firmado</button></form></>}
      {c.estado === "firma_cargada" && <p className="nota">Tu contrato firmado está en validación por la Delegación.</p>}
      {c.estado === "firmado" && <p className="nota">Contrato firmado y validado. Vigencia hasta {fechaCorta(c.fecha_fin)}.
        {" "}<Link href={`/solicitudes/${id}/datos-bancarios`}>Registrar mis datos bancarios (CLABE)</Link></p>}
      {c.estado === "vencido" && <p className="s2-mensaje error">Venció el plazo de firma y la solicitud causó baja.</p>}
    </section>
    {c.programa_clave === "capturando_carbono" && c.estado === "firmado" && <section className="tarjeta"><h2>Informe de actividades</h2>
      <p className="eyebrow">HU-20 · Rol: Beneficiario</p>
      {informe ? <p>Informe entregado el {fechaCorta(informe.entregado_en)} con {informe.evidencias} evidencia(s).{informe.extemporaneo && " Se recibió fuera de plazo (extemporáneo)."}</p> :
        c.estado_solicitud !== "contratada" ? <p className="nota">El informe ya no está disponible para esta solicitud.</p> :
        <form className="formulario" onSubmit={entregarInforme}>
          <label className="s2-campo">Periodo que se reporta<input readOnly value={c.fecha_fin ? "Hasta " + fechaCorta(c.fecha_fin) : ""} /></label>
          <label className="s2-campo">Actividades realizadas (comprometidas en el contrato)<textarea readOnly rows={3} value={c.actividades} /></label>
          <label className="s2-campo">Informe final, FO-PB-509-A (PDF)<input name="informe" type="file" accept="application/pdf" /></label>
          <label className="s2-campo">Evidencia fotográfica<input name="evidencias" type="file" multiple /></label>
          <button className="s2-boton primario" type="submit">Enviar informe</button>
          <p className="nota">Verifica: HU-20-CA-1 · HU-20-CA-2 · Servicios: SRV-04, SRV-06</p></form>}
    </section>}
  </div>;
}
export default function PaginaMiContrato() { return <ProtegidaPorSesion permiso="solicitudes.gestionar_propias"><Contenido /></ProtegidaPorSesion>; }
