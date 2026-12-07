"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Apoyo = { folio: string; programa: string; nombre: string; superficie_considerada_ha: string; tope_aplicado: boolean; monto_total: string; fijo: boolean;
  ministraciones: { id: number; numero: number; porcentaje: string; monto: string; condicion_texto: string; estado: string }[] };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const [a, setA] = useState<Apoyo | null>(null);
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { api.obtener<Apoyo>(`/api/apoyos/solicitudes/${id}`).then(setA).catch((e) => { if (!(e instanceof ErrorApi && e.estado === 404)) setMensaje(e.message); }); }, [id]);
  async function calcular() {
    try { setA(await api.accion<Apoyo>(`/api/apoyos/solicitudes/${id}`)); setMensaje("Apoyo calculado."); } catch (e) { setMensaje((e as Error).message); }
  }
  return <div className="sprint2-page">
    <Link href="/apoyos">← Apoyos</Link>
    <p className="eyebrow">HU-22 · Finanzas</p>
    <h1>Apoyo de la solicitud {a?.folio ?? id}</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {tiene("apoyos.calcular") && !a?.fijo && <div className="acciones"><button className="s2-boton primario" onClick={() => void calcular()}>{a ? "Recalcular" : "Calcular apoyo y ministraciones"}</button></div>}
    {a && <section className="tarjeta"><h2>{a.programa}</h2>
      <p>{a.nombre} · Superficie considerada {a.superficie_considerada_ha} ha{a.tope_aplicado && " (se aplicó el tope del programa)"} · <strong>Monto total {dinero(a.monto_total)}</strong></p>
      {a.fijo && <p className="nota">El cálculo quedó fijo: ya existe una solicitud de pago.</p>}
      <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>#</th><th>%</th><th>Monto</th><th>Condición</th><th>Estado</th></tr></thead>
        <tbody>{a.ministraciones.map((m) => <tr key={m.id}><td>{m.numero}</td><td>{m.porcentaje} %</td><td>{dinero(m.monto)}</td><td>{m.condicion_texto}</td><td>{m.estado}</td></tr>)}</tbody></table></div>
      <p className="nota">Calendario de referencia por confirmar con el área.</p></section>}
  </div>;
}
export default function PaginaApoyo() { return <ProtegidaPorSesion permiso="apoyos.ver"><Contenido /></ProtegidaPorSesion>; }
