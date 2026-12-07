"use client";

import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type PorSolicitar = { ministracion_id: number; numero: number; folio: string; programa: string; nombre: string; monto: string; condicion: string; estado_solicitud: string; lista: boolean };
type SolicitudPago = { cuenta: { clabe: string; banco: string } | null; estado_solicitud: string; id: number; numero: number; folio: string; programa: string; nombre: string; monto: string; estado: string; fecha_limite_pago: string;
  pago: { fecha: string; medio: string; referencia: string; con_retraso: boolean } | null };
const hoy = () => new Date().toLocaleDateString("en-CA");

function Contenido() {
  const { tiene } = useSesion();
  const [d, setD] = useState<{ por_solicitar: PorSolicitar[]; solicitudes: SolicitudPago[] } | null>(null);
  const [referencias, setReferencias] = useState<Record<number, string>>({});
  const [medios, setMedios] = useState<Record<number, string>>({});
  const [mensaje, setMensaje] = useState("");
  const cargar = () => api.obtener<{ por_solicitar: PorSolicitar[]; solicitudes: SolicitudPago[] }>("/api/pagos").then(setD).catch((e) => setMensaje(e.message));
  useEffect(() => { void cargar(); }, []);
  async function solicitar(id: number) {
    try { await api.accion(`/api/pagos/ministraciones/${id}/solicitar`); setMensaje("Solicitud de pago generada."); await cargar(); } catch (e) { setMensaje((e as Error).message); }
  }
  async function pagar(s: SolicitudPago) {
    try {
      await api.enviarJson(`/api/pagos/solicitudes/${s.id}/pagar`, { fecha: hoy(), monto: s.monto, medio: medios[s.id] ?? "cheque", referencia: referencias[s.id] ?? "" });
      setMensaje("Pago registrado."); await cargar();
    } catch (e) { setMensaje((e as Error).message); }
  }
  if (!d) return <p>{mensaje || "Cargando…"}</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-23 · HU-24 · Pagos</p>
    <h1>Pagos de ministraciones</h1>
    <p className="nota">El pago se registra con cheque o depósito; el depósito exige la CLABE de la persona beneficiaria (HU-19). Quién paga en CC, PS y RHF está por confirmar con el área.</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <section className="tarjeta"><h2>Ministraciones por solicitar</h2>
      {!d.por_solicitar.length ? <p className="s2-vacio">No hay ministraciones programadas.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Folio</th><th>Programa</th><th>#</th><th>Monto</th><th>Condición</th><th></th></tr></thead>
          <tbody>{d.por_solicitar.map((m) => <tr key={m.ministracion_id}><td>{m.folio}</td><td>{m.programa}</td><td>{m.numero}</td><td>{dinero(m.monto)}</td>
            <td>{m.condicion === "firma_contrato" ? "Al firmar" : "Tras la verificación"}</td>
            <td>{m.lista ? (tiene("pagos.solicitar") && <button className="s2-boton secundario" onClick={() => void solicitar(m.ministracion_id)}>Solicitar pago</button>) :
              <span className="nota">Aún no cumple su condición</span>}</td></tr>)}</tbody></table></div>}
    </section>
    <section className="tarjeta"><h2>Solicitudes de pago</h2>
      {!d.solicitudes.length ? <p className="s2-vacio">Todavía no hay solicitudes de pago.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>Folio</th><th>#</th><th>Monto</th><th>Límite</th><th>Estado</th><th>Pago</th></tr></thead>
          <tbody>{d.solicitudes.map((s) => <tr key={s.id}><td>{s.folio}</td><td>{s.numero}</td><td>{dinero(s.monto)}</td><td>{fechaCorta(s.fecha_limite_pago)}</td>
            <td><span className={`s2-etiqueta ${s.estado === "pagada" ? "s2-exito" : s.estado === "vencida" ? "s2-error" : "s2-aviso"}`}>{s.estado}</span></td>
            <td>{s.pago ? `${s.pago.medio === "deposito" ? "Depósito" : "Cheque"} ${s.pago.referencia} (${fechaCorta(s.pago.fecha)})${s.pago.con_retraso ? " · con retraso" : ""}` :
              s.estado === "cancelada" ? "Cancelada (baja)" : tiene("pagos.registrar") ? <>
                <select value={medios[s.id] ?? "cheque"} onChange={(e) => setMedios({ ...medios, [s.id]: e.target.value })}>
                  <option value="cheque">Cheque</option><option value="deposito">Depósito</option></select>
                {(medios[s.id] ?? "cheque") === "deposito" && <span className="nota">{s.cuenta ? ` CLABE ${s.cuenta.clabe} (${s.cuenta.banco}) ` : " Sin CLABE registrada "}</span>}
                <input placeholder={(medios[s.id] ?? "cheque") === "deposito" ? "Clave de rastreo" : "Núm. de cheque"} value={referencias[s.id] ?? ""} onChange={(e) => setReferencias({ ...referencias, [s.id]: e.target.value })} />
                <button className="s2-boton primario" onClick={() => void pagar(s)}>Registrar pago</button></> : "—"}</td></tr>)}</tbody></table></div>}
    </section>
  </div>;
}
export default function PaginaPagos() { return <ProtegidaPorSesion permiso="pagos.ver"><Contenido /></ProtegidaPorSesion>; }
