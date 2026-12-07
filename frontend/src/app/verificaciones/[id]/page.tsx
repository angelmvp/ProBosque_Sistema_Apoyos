"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Verificacion = { porcentaje_cumplimiento: string; minimo_requerido: string; cumple: boolean; observaciones: string; tiene_minuta: boolean };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [v, setV] = useState<Verificacion | null | undefined>(undefined);
  const [porcentaje, setPorcentaje] = useState("");
  const [observaciones, setObservaciones] = useState("");
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { api.obtener<{ verificacion: Verificacion | null }>(`/api/cumplimiento/solicitudes/${id}`).then((r) => setV(r.verificacion)).catch((e) => setMensaje(e.message)); }, [id]);
  async function verificar() {
    try { setV(await api.enviarJson<Verificacion>(`/api/cumplimiento/solicitudes/${id}/verificacion`, { porcentaje_cumplimiento: porcentaje, observaciones })); setMensaje("Verificación registrada y minuta emitida."); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (v === undefined) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  return <div className="sprint2-page">
    <Link href="/verificaciones">← Verificaciones</Link>
    <p className="eyebrow">HU-21 · Delegación</p>
    <h1>Verificación de la solicitud {id}</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {!v ? <section className="tarjeta"><h2>Resultado de la verificación</h2>
      <label>Porcentaje de cumplimiento (0 a 100)<input inputMode="decimal" value={porcentaje} onChange={(e) => setPorcentaje(e.target.value)} /></label>
      <label>Observaciones<textarea rows={3} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} /></label>
      <p className="nota">Mínimos de referencia: RHF 70 %, PS 100 %, CC 70 %. Por debajo del mínimo se abre un posible incumplimiento y no se solicita el pago.</p>
      <div className="acciones"><button className="s2-boton primario" onClick={() => void verificar()}>Registrar verificación y emitir minuta</button></div></section> :
      <section className="tarjeta"><h2>{v.cumple ? "Cumple" : "No cumple"}</h2>
        <p>Cumplimiento {v.porcentaje_cumplimiento} % frente al mínimo de {v.minimo_requerido} %. {v.cumple ? "Se solicitó el pago final." : "Queda como posible incumplimiento."}</p>
        {v.tiene_minuta && <VisorPdf ruta={`/api/cumplimiento/solicitudes/${id}/minuta`} titulo="Minuta" nombreDescarga={`minuta-${id}.pdf`} alto="45vh" />}</section>}
  </div>;
}
export default function PaginaVerificacion() { return <ProtegidaPorSesion permiso="cumplimiento.verificar"><Contenido /></ProtegidaPorSesion>; }
