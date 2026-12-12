"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Apoyo = { folio: string; programa: string; nombre: string; superficie_considerada_ha: string; tope_aplicado: boolean; monto_total: string; fijo: boolean; vista_previa?: boolean;
  ministraciones: { id: number; numero: number; porcentaje: string; monto: string; condicion_texto: string; estado: string }[] };

/** HU-22: mockup HU22 «Cálculo del monto a pagar» (desglose, monto total y «Confirmar cálculo»). */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const [a, setA] = useState<Apoyo | null>(null);
  const [mensaje, setMensaje] = useState("");
  const puedeCalcular = tiene("apoyos.calcular");
  // Sin cálculo guardado se muestra la vista previa (lo que se guardará con «Confirmar cálculo»).
  useEffect(() => {
    api.obtener<Apoyo>(`/api/apoyos/solicitudes/${id}`).then(setA).catch((e) => {
      if (!(e instanceof ErrorApi && e.estado === 404)) { setMensaje(e.message); return; }
      if (!puedeCalcular) { setMensaje("Todavía no se calcula el apoyo de esta solicitud."); return; }
      api.obtener<Apoyo>(`/api/apoyos/solicitudes/${id}/vista-previa`).then(setA).catch((e2) => setMensaje((e2 as Error).message));
    });
  }, [id, puedeCalcular]);
  async function calcular() {
    try { setA(await api.accion<Apoyo>(`/api/apoyos/solicitudes/${id}`)); setMensaje("Cálculo confirmado."); } catch (e) { setMensaje((e as Error).message); }
  }
  const superficie = a ? Number(a.superficie_considerada_ha) : 0;
  const tarifa = a && superficie ? Number(a.monto_total) / superficie : 0;
  return <div className="sprint2-page">
    <Link href="/apoyos">← Apoyos</Link>
    <p className="eyebrow">HU-22 · Rol: Administración · Folio {a?.folio ?? id}</p>
    <h1>Cálculo del monto a pagar</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {a?.vista_previa && <p className="s2-mensaje" role="status">Vista previa: revisa el desglose y pulsa «Confirmar cálculo» para guardarlo.</p>}
    {a ? <section className="tarjeta"><h2>Desglose</h2>
      <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Concepto</th><th>Cantidad</th><th>Tarifa</th><th>Importe</th></tr></thead>
        <tbody><tr><td>{a.programa}{a.tope_aplicado && " (tope del programa aplicado)"}</td><td>{a.superficie_considerada_ha} ha</td>
          <td>{superficie ? dinero(tarifa.toFixed(2)) : "—"}</td><td>{dinero(a.monto_total)}</td></tr>
          <tr className="s2-fila-total"><td><strong>Monto total a pagar</strong></td><td></td><td></td><td><strong>{dinero(a.monto_total)}</strong></td></tr></tbody></table></div>
    </section> : !mensaje && <p>Cargando…</p>}
    {a && <section className="tarjeta"><h2>Ministraciones</h2>
      <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>#</th><th>%</th><th>Monto</th><th>Condición</th><th>Estado</th></tr></thead>
        <tbody>{a.ministraciones.map((m) => <tr key={m.id}><td>{m.numero}</td><td>{m.porcentaje} %</td><td>{dinero(m.monto)}</td><td>{m.condicion_texto}</td><td>{m.estado}</td></tr>)}</tbody></table></div>
      {a.fijo && <p className="nota">El cálculo quedó fijo: ya existe una solicitud de pago.</p>}
    </section>}
    <p className="nota s2-nota-verde">Las tarifas y la fórmula salen de las reglas de cada programa (HU-03) y están por confirmar. Aquí se muestran como parámetros, no como valores fijos.</p>
    {puedeCalcular && a && !a.fijo && <div className="acciones s2-acciones-derecha"><button className="s2-boton primario" onClick={() => void calcular()}>Confirmar cálculo</button></div>}
    <p className="nota">Verifica: HU-22-CA-1 · HU-22-CA-2 · Servicios: SRV-08</p>
  </div>;
}
export default function PaginaApoyo() { return <ProtegidaPorSesion permiso="apoyos.ver"><Contenido /></ProtegidaPorSesion>; }
