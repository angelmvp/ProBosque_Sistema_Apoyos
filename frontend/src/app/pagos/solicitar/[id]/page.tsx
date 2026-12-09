"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type PorSolicitar = { ministracion_id: number; numero: number; folio: string; programa: string; nombre: string; monto: string; condicion: string; estado_solicitud: string; lista: boolean };

/** HU-23: mockup HU23 «Solicitud de pago». El botón se habilita cuando todas las condiciones cumplen. */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { tiene } = useSesion();
  const [m, setM] = useState<PorSolicitar | null | undefined>(undefined);
  const [mensaje, setMensaje] = useState("");
  useEffect(() => {
    api.obtener<{ por_solicitar: PorSolicitar[] }>("/api/pagos").then((d) => setM(d.por_solicitar.find((x) => String(x.ministracion_id) === id) ?? null)).catch((e) => setMensaje(e.message));
  }, [id]);
  async function solicitar() {
    try { await api.accion(`/api/pagos/ministraciones/${id}/solicitar`); router.push("/pagos"); } catch (e) { setMensaje((e as Error).message); }
  }
  if (m === undefined) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  if (m === null) return <div className="sprint2-page"><Link href="/pagos">← Pagos</Link><p className="s2-vacio">Esta ministración ya no está por solicitar.</p></div>;
  const verificada = m.condicion === "firma_contrato" || m.lista;
  const condiciones: [string, string, boolean][] = [
    ["Convenio firmado (HU-18)", "Cumple", true],
    ["Datos bancarios registrados (HU-19)", "Se exigen solo para pago por depósito", true],
    ["Verificación de cumplimiento (HU-21)", verificada ? "Cumple" : "Pendiente", verificada],
    ["Monto calculado (HU-22)", "Cumple", true],
  ];
  return <div className="sprint2-page">
    <Link href="/pagos">← Pagos</Link>
    <p className="eyebrow">HU-23 · Rol: Administración · Folio {m.folio}</p>
    <h1>Solicitud de pago</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Condiciones para solicitar el pago</h2>
        {condiciones.map(([t, e, ok]) => <p key={t}>{t}: <span className={`s2-etiqueta ${ok ? "s2-exito" : "s2-aviso"}`}>{e}</span></p>)}
        <p className="nota">El botón se habilita cuando todas las condiciones cumplen.</p></section>
      <section className="tarjeta"><h2>Resumen</h2>
        <p>Beneficiario: {m.nombre}</p>
        <p>Programa: {m.programa} · Ministración {m.numero}</p>
        <p>Monto: {dinero(m.monto)}</p>
        <div className="acciones">
          <Link className="s2-boton secundario" href={`/expedientes`}>Ver expediente</Link>
          {tiene("pagos.solicitar") && <button className="s2-boton primario" disabled={!verificada} onClick={() => void solicitar()}>Solicitar pago</button>}
        </div></section>
    </div>
    <p className="nota">Verifica: HU-23-CA-1 · HU-23-CA-2 · Servicios: SRV-08, SRV-07</p>
  </div>;
}
export default function PaginaSolicitarPago() { return <ProtegidaPorSesion permiso="pagos.ver"><Contenido /></ProtegidaPorSesion>; }
