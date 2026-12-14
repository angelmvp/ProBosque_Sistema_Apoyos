"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type PorSolicitar = { ministracion_id: number; numero: number; folio: string; programa: string; nombre: string; monto: string; porcentaje: string; condicion: string; lista: boolean };
type FilaNomina = { id: number; folio: string; nombre: string; monto: string; solicitada_en: string; motivo?: string };
type Nomina = { elegibles: FilaNomina[]; omitidas: FilaNomina[]; total: string };
type SolicitudPago = { id: number; numero: number; folio: string; monto: string; porcentaje: string; estado: string; fecha_limite_pago: string;
  pago: { fecha: string; medio: string; referencia: string; con_retraso: boolean } | null };

/** Bandeja de HU-23 y HU-24: cada fila abre su pantalla por folio (mockups HU23 y HU24). */
function Contenido() {
  const { tiene } = useSesion();
  const [d, setD] = useState<{ por_solicitar: PorSolicitar[]; solicitudes: SolicitudPago[] } | null>(null);
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { api.obtener<{ por_solicitar: PorSolicitar[]; solicitudes: SolicitudPago[] }>("/api/pagos").then(setD).catch((e) => setMensaje(e.message)); }, []);
  const [nomina, setNomina] = useState<Nomina | null>(null);
  const cargarNomina = () => api.obtener<Nomina>("/api/pagos/nomina").then(setNomina).catch(() => setNomina(null));
  useEffect(() => { if (tiene("pagos.registrar")) void cargarNomina(); }, [tiene]);
  async function procesar() {
    try {
      const r = await api.enviarJson<{ lote: string; pagados: number[] }>("/api/pagos/nomina/procesar", {});
      setMensaje(`Lote ${r.lote} procesado por transferencia: ${r.pagados.length} pago(s).`);
      setD(await api.obtener("/api/pagos")); await cargarNomina();
    } catch (e) { setMensaje((e as Error).message); }
  }
  if (!d) return <p>{mensaje || "Cargando…"}</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-23 · HU-24 · Pagos</p>
    <h1>Pagos de ministraciones</h1>
    <p className="nota">El pago se registra con cheque o depósito; el depósito exige la CLABE de la persona beneficiaria (HU-19). Quién paga en CC, PS y RHF está por confirmar con el área.</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {tiene("pagos.registrar") && nomina && <section className="tarjeta"><h2>Nómina de pagos</h2>
      <p className="nota">Pagos completos y elegibles, del más antiguo al más reciente. Se pagan por transferencia a la CLABE registrada, con la fecha del sistema.</p>
      {!nomina.elegibles.length ? <p className="s2-vacio">No hay pagos elegibles para el lote.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Orden</th><th>Folio</th><th>Persona</th><th>Monto</th></tr></thead>
          <tbody>{nomina.elegibles.map((f, i) => <tr key={f.id}><td>{i + 1}</td><td>{f.folio}</td><td>{f.nombre}</td><td>{dinero(f.monto)}</td></tr>)}</tbody></table></div>}
      {nomina.omitidas.map((f) => <p key={f.id} className="nota">{f.folio}: fuera del lote. {f.motivo}</p>)}
      <button type="button" className="s2-boton primario" disabled={!nomina.elegibles.length} onClick={() => void procesar()}>Procesar nómina ({dinero(nomina.total)})</button>
    </section>}
    <section className="tarjeta"><h2>Ministraciones por solicitar</h2>
      {!d.por_solicitar.length ? <p className="s2-vacio">No hay ministraciones programadas.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Folio</th><th>Programa</th><th>Ministración</th><th>Monto</th><th>Condición</th><th></th></tr></thead>
          <tbody>{d.por_solicitar.map((m) => <tr key={m.ministracion_id}><td>{m.folio}</td><td>{m.programa}</td><td>{m.numero} · {m.porcentaje} %</td><td>{dinero(m.monto)}</td>
            <td>{m.condicion === "firma_contrato" ? "Al firmar" : "Tras la verificación"}</td>
            <td>{m.lista ? (tiene("pagos.solicitar") && <Link className="s2-enlace" href={`/pagos/solicitar/${m.ministracion_id}`}>Solicitar pago</Link>) :
              <span className="nota">Aún no cumple su condición</span>}</td></tr>)}</tbody></table></div>}
    </section>
    <section className="tarjeta"><h2>Solicitudes de pago</h2>
      {!d.solicitudes.length ? <p className="s2-vacio">Todavía no hay solicitudes de pago.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Folio</th><th>Ministración</th><th>Monto</th><th>Límite</th><th>Estado</th><th>Pago</th><th></th></tr></thead>
          <tbody>{d.solicitudes.map((s) => <tr key={s.id}><td>{s.folio}</td><td>{s.numero} · {s.porcentaje} %</td><td>{dinero(s.monto)}</td><td>{fechaCorta(s.fecha_limite_pago)}</td>
            <td><span className={`s2-etiqueta ${s.estado === "pagada" ? "s2-exito" : s.estado === "vencida" ? "s2-error" : "s2-aviso"}`}>{s.estado}</span></td>
            <td>{s.pago ? `${s.pago.medio === "deposito" ? "Depósito" : "Cheque"} ${s.pago.referencia} (${fechaCorta(s.pago.fecha)})${s.pago.con_retraso ? " · con retraso" : ""}` : s.estado === "cancelada" ? "Cancelada (baja)" : "—"}</td>
            <td><Link className="s2-enlace" href={`/pagos/registrar/${s.id}`}>{s.pago || s.estado === "cancelada" ? "Ver" : tiene("pagos.registrar") ? "Registrar pago" : "Ver"}</Link></td></tr>)}</tbody></table></div>}
    </section>
  </div>;
}
export default function PaginaPagos() { return <ProtegidaPorSesion permiso="pagos.ver"><Contenido /></ProtegidaPorSesion>; }
