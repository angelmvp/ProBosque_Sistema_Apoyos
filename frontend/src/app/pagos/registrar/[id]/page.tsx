"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type SolicitudPago = { cuenta: { clabe: string; banco: string } | null; id: number; numero: number; folio: string; programa: string; nombre: string; monto: string; estado: string;
  fecha_limite_pago: string; pago: { fecha: string; medio: string; referencia: string; con_retraso: boolean } | null };
const hoy = () => new Date().toLocaleDateString("en-CA");

/** HU-24: mockup HU24 «Pago al beneficiario» (resumen, referencia, fecha y «Confirmar pago»). */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { tiene } = useSesion();
  const [s, setS] = useState<SolicitudPago | null | undefined>(undefined);
  const [medio, setMedio] = useState("cheque");
  const [referencia, setReferencia] = useState("");
  const [fecha, setFecha] = useState(hoy());
  const [mensaje, setMensaje] = useState("");
  useEffect(() => {
    api.obtener<{ solicitudes: SolicitudPago[] }>("/api/pagos").then((d) => setS(d.solicitudes.find((x) => String(x.id) === id) ?? null)).catch((e) => setMensaje(e.message));
  }, [id]);
  async function pagar() {
    if (!s) return;
    try { await api.enviarJson(`/api/pagos/solicitudes/${s.id}/pagar`, { fecha, monto: s.monto, medio, referencia }); router.push("/pagos"); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (s === undefined) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  if (s === null) return <div className="sprint2-page"><Link href="/pagos">← Pagos</Link><p className="s2-vacio">No se encontró la solicitud de pago.</p></div>;
  const pendiente = s.estado !== "pagada" && s.estado !== "cancelada" && !s.pago;
  return <div className="sprint2-page">
    <Link href="/pagos">← Pagos</Link>
    <p className="eyebrow">HU-23 / HU-24 · Rol: Administración · Folio {s.folio}</p>
    <h1>Pago al beneficiario</h1>
    <p className="nota">Estado: <strong>{s.estado === "pagada" ? "Pagado" : s.estado === "cancelada" ? "Cancelada (baja)" : "Pago solicitado"}</strong></p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Resumen del apoyo</h2>
        <p>Beneficiario: {s.nombre} · {s.programa} · Ministración {s.numero}</p>
        <p>Monto calculado: {dinero(s.monto)}</p>
        <p>Verificación de cumplimiento: Cumple</p>
        <p>Cuenta bancaria registrada: {s.cuenta ? `${s.cuenta.clabe} (${s.cuenta.banco})` : "Sin CLABE registrada"}</p>
        <p>Fecha límite de pago: {fechaCorta(s.fecha_limite_pago)}</p></section>
      <section className="tarjeta"><h2>Registrar pago</h2>
        {s.pago ? <p>{s.pago.medio === "deposito" ? "Depósito" : "Cheque"} · referencia {s.pago.referencia} · {fechaCorta(s.pago.fecha)}{s.pago.con_retraso && " · con retraso"}</p> :
          pendiente && tiene("pagos.registrar") ? <>
            <label className="s2-campo">Medio de pago<select value={medio} onChange={(e) => setMedio(e.target.value)}><option value="cheque">Cheque</option><option value="deposito">Depósito</option></select></label>
            <label className="s2-campo">Referencia de pago<input value={referencia} placeholder={medio === "deposito" ? "Clave de rastreo" : "Núm. de cheque"} onChange={(e) => setReferencia(e.target.value)} /></label>
            <label className="s2-campo">Fecha de pago<input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
            <div className="acciones"><button className="s2-boton primario" onClick={() => void pagar()}>Confirmar pago</button></div></> : <p className="nota">No hay pago por registrar.</p>}
      </section>
    </div>
    <p className="nota">Verifica: HU-24-CA-1 · HU-24-CA-2 · Servicios: SRV-08, SRV-07 · Sin conexión con sistemas externos: el pago se registra manualmente.</p>
  </div>;
}
export default function PaginaRegistrarPago() { return <ProtegidaPorSesion permiso="pagos.ver"><Contenido /></ProtegidaPorSesion>; }
