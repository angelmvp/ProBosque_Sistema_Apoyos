"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Detalle = { titulo: string; programa: string; cerrada: boolean; tiene_pdf: boolean; bloqueos: { folio: string; motivo: string }[];
  resumen: { beneficiarias: number; monto_pagado: string; bajas: number; reintegros_pendientes: number; lista_espera_no_atendida: number;
    no_aprobadas: number; no_procedentes: number; desechadas: number; sin_concluir: number } };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<Detalle | null>(null);
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { api.obtener<Detalle>(`/api/cierre/convocatorias/${id}`).then(setD).catch((e) => setMensaje(e.message)); }, [id]);
  async function cerrar() {
    if (!window.confirm("Al cerrar, las solicitudes pagadas pasan a concluida y la convocatoria ya no admite operaciones. ¿Cerrar?")) return;
    try { setD(await api.accion<Detalle>(`/api/cierre/convocatorias/${id}/cerrar`)); setMensaje("Convocatoria cerrada."); } catch (e) { setMensaje((e as Error).message); }
  }
  if (!d) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const r = d.resumen;
  return <div className="sprint2-page">
    <Link href="/cierre">← Cierre del ejercicio</Link>
    <p className="eyebrow">HU-26 · Rol: Administración / Dirección General · {d.titulo}</p>
    <h1>Cierre de expediente · {d.programa}</h1>
    <p className="nota">{d.titulo} · {d.cerrada ? "Cerrada" : "Abierta"}</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <section className="tarjeta"><h2>Condiciones de cierre</h2>
      {d.bloqueos.length === 0 ? <p><span className="s2-etiqueta s2-exito">Cumple</span> Pagos registrados, sin incumplimientos abiertos y documentación completa.</p> :
        <><p><span className="s2-etiqueta s2-error">No cumple</span> No se puede cerrar todavía:</p><ul>{d.bloqueos.map((b, n) => <li key={n}>{b.folio}: {b.motivo}</li>)}</ul></>}
      <p className="nota">Si alguna condición no cumple, el cierre queda bloqueado y se indica cuál.</p></section>
    <section className="tarjeta"><h2>Historial del trámite</h2>
      <div className="s2-resumen">
        <div><strong>Personas beneficiarias</strong>{r.beneficiarias}</div><div><strong>Monto pagado</strong>{dinero(r.monto_pagado)}</div>
        <div><strong>Bajas</strong>{r.bajas}</div><div><strong>Reintegros pendientes</strong>{r.reintegros_pendientes}</div>
        <div><strong>Lista de espera no atendida</strong>{r.lista_espera_no_atendida}</div><div><strong>Sin concluir</strong>{r.sin_concluir}</div>
        <div><strong>No aprobadas</strong>{r.no_aprobadas}</div><div><strong>No procedentes</strong>{r.no_procedentes}</div>
      </div></section>
    {!d.cerrada && <div className="acciones"><button className="s2-boton primario" disabled={d.bloqueos.length > 0} onClick={() => void cerrar()}>Cerrar el ejercicio</button></div>}
    <p className="nota">Verifica: HU-26-CA-1 · HU-26-CA-2 · Servicios: SRV-07</p>
    <section className="tarjeta"><h2>Padrón de personas beneficiarias</h2>
      <p className="nota">Quienes ya recibieron el apoyo (con pago registrado), con nombre censurado.</p>
      <VisorPdf ruta={`/api/cierre/convocatorias/${id}/padron`} titulo="Padrón" nombreDescarga={`padron-${id}.pdf`} alto="45vh" /></section>
    {d.cerrada && d.tiene_pdf && <section className="tarjeta"><h2>Resultados del cierre</h2>
      <VisorPdf ruta={`/api/cierre/convocatorias/${id}/archivo`} titulo="Cierre" nombreDescarga={`cierre-${id}.pdf`} alto="45vh" /></section>}
  </div>;
}
export default function PaginaCierreConvocatoria() { return <ProtegidaPorSesion permiso="cierre.ejecutar"><Contenido /></ProtegidaPorSesion>; }
