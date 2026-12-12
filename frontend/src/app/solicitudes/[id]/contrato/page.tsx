"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Contrato = { id: number; estado: string; programa_clave: string; estado_solicitud: string; monto_total: string; superficie_ha: string;
  actividades: string; fecha_limite_firma: string | null; dias_habiles_restantes: number | null; fecha_fin: string | null; motivo_rechazo_firma: string;
  archivo_id: number | null; tiene_firmado: boolean; archivo_firmado_id: number | null };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [c, setC] = useState<Contrato | null>(null);
  const [mensaje, setMensaje] = useState("");
  const cargar = async () => {
    try {
      setC(await api.obtener<Contrato>(`/api/contratos/mio/${id}`));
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
  if (!c) return <div className="sprint2-page"><Link href="/solicitudes">← Mis solicitudes</Link><p>{mensaje || "Cargando…"}</p></div>;
  // Si ya subió su contrato firmado, el visor muestra ese; si no, el contrato para firma.
  const visor = c.tiene_firmado
    ? { ruta: `/api/contratos/mio/${id}/archivo-firmado?v=${c.archivo_firmado_id ?? 0}`, titulo: "Mi contrato firmado", descarga: "contrato-firmado.pdf" }
    : { ruta: `/api/contratos/mio/${id}/archivo?v=${c.archivo_id ?? 0}`, titulo: "Contrato para firma", descarga: "contrato.pdf" };
  // La Delegación rechazó la firma: el contrato regresa a `liberado` con el motivo.
  const rechazada = c.estado === "liberado" && !!c.motivo_rechazo_firma;
  return <div className="sprint2-page s2-contrato-ancha">
    <Link href="/solicitudes">← Mis solicitudes</Link>
    <p className="eyebrow">HU-18 · Persona beneficiaria</p>
    <h1>Mi contrato</h1>
    <p className="nota">Superficie {c.superficie_ha} ha · Monto {dinero(c.monto_total)} · Estado: <strong>{rechazada ? "firma rechazada: corrígela y súbela de nuevo" : c.estado.replace("_", " ")}</strong></p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
        <div className="s2-rejilla dos">
      <section className="tarjeta">
        {c.estado === "liberado" && <><h2>{rechazada ? "Acción pendiente: corregir tu contrato firmado" : "Acción pendiente: firmar tu contrato"}</h2>
          {rechazada && <p className="s2-mensaje error">La Delegación rechazó el contrato que subiste. Motivo: {c.motivo_rechazo_firma}</p>}
          <p>Tienes hasta el <strong>{fechaCorta(c.fecha_limite_firma)}</strong>
            {c.dias_habiles_restantes !== null && ` (${c.dias_habiles_restantes} días hábiles)`}. Si no lo haces, se dará de baja tu apoyo.</p>
          <ol>
            <li>Descarga el contrato. <a className="s2-boton secundario" href={`/api/contratos/mio/${id}/archivo?v=${c.archivo_id ?? 0}&descargar=true`}>Descargar contrato</a></li>
            <li>Imprímelo y fírmalo.</li>
            <li>Escanea ese mismo contrato firmado y súbelo en PDF.</li>
          </ol>
          <form className="formulario" onSubmit={subirFirmado}><label>Contrato firmado (PDF)<input name="archivo" type="file" accept="application/pdf" /></label>
            <button className="s2-boton primario" type="submit">Enviar contrato firmado</button></form></>}
        {c.estado === "firma_cargada" && <><h2>Contrato firmado enviado</h2>
          <p className="nota">Tu contrato firmado está en validación por la Delegación. A la derecha ves el PDF que subiste.</p></>}
        {c.estado === "firmado" && <><h2>Contrato firmado y validado</h2>
          <p className="nota">Vigencia hasta {fechaCorta(c.fecha_fin)}.</p>
          <p><Link href={`/solicitudes/${id}/datos-bancarios`}>Registrar mis datos bancarios (CLABE)</Link></p></>}
        {c.estado === "vencido" && <><h2>Contrato vencido</h2>
          <p className="s2-mensaje error">Venció el plazo de firma y la solicitud causó baja.</p></>}
        {c.tiene_firmado && <p><a href={`/api/contratos/mio/${id}/archivo?v=${c.archivo_id ?? 0}&descargar=true`}>Descargar el contrato original (sin firma)</a></p>}
        <h2>Actividades del contrato</h2>
        <p>{c.actividades}</p>
      </section>
      <section className="tarjeta"><h2>{visor.titulo}</h2>
        <VisorPdf ruta={visor.ruta} titulo={visor.titulo} nombreDescarga={visor.descarga} alto="70vh" />
      </section>
    </div>
  </div>;
}
export default function PaginaMiContrato() { return <ProtegidaPorSesion permiso="solicitudes.gestionar_propias"><Contenido /></ProtegidaPorSesion>; }
