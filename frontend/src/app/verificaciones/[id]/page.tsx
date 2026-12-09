"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Verificacion = { porcentaje_cumplimiento: string; minimo_requerido: string; cumple: boolean; observaciones: string; tiene_minuta: boolean };
const COMPROBACIONES = ["Actividades coinciden con lo comprometido en el convenio", "Superficie verificada coincide con la reportada",
  "Evidencia fotográfica corresponde al predio"];

/** HU-21: mockups HU21 «Verificación de cumplimiento» y HU21b «Minuta de verificación y solicitud de pago». */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [v, setV] = useState<Verificacion | null | undefined>(undefined);
  const [marcas, setMarcas] = useState<boolean[]>(COMPROBACIONES.map(() => false));
  const [porcentaje, setPorcentaje] = useState("");
  const [observaciones, setObservaciones] = useState("");
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { api.obtener<{ verificacion: Verificacion | null }>(`/api/cumplimiento/solicitudes/${id}`).then((r) => setV(r.verificacion)).catch((e) => setMensaje(e.message)); }, [id]);
  async function verificar() {
    const hechas = COMPROBACIONES.filter((_, i) => marcas[i]).map((t) => `✔ ${t}`).join("\n");
    const texto = [hechas, observaciones].filter(Boolean).join("\n");
    try { setV(await api.enviarJson<Verificacion>(`/api/cumplimiento/solicitudes/${id}/verificacion`, { porcentaje_cumplimiento: porcentaje, observaciones: texto })); setMensaje("Verificación registrada y minuta emitida."); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (v === undefined) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  return <div className="sprint2-page">
    <Link href="/verificaciones">← Verificaciones</Link>
    <p className="eyebrow">HU-21 · Rol: Delegación Regional Forestal · Solicitud {id}</p>
    <h1>{v ? "Minuta de verificación y solicitud de pago" : "Verificación de cumplimiento"}</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {!v ? <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Verificación en campo</h2>
        {COMPROBACIONES.map((t, i) => <label key={t} className="s2-check"><input type="checkbox" checked={marcas[i]}
          onChange={(e) => setMarcas(marcas.map((m, j) => (j === i ? e.target.checked : m)))} /> {t}</label>)}
        <label className="s2-campo">Observaciones<textarea rows={3} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} /></label>
      </section>
      <section className="tarjeta"><h2>Resultado</h2>
        <label className="s2-campo">Porcentaje de cumplimiento (0 a 100)<input inputMode="decimal" value={porcentaje} onChange={(e) => setPorcentaje(e.target.value)} /></label>
        <p className="nota">Mínimos de referencia: RHF 70 %, PS 100 %, CC 70 %. Cumple o No cumple se determina contra ese mínimo; por debajo se abre un posible incumplimiento y no se solicita el pago.</p>
        <div className="acciones"><button className="s2-boton primario" onClick={() => void verificar()}>Registrar verificación</button></div>
      </section>
    </div> : <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Minuta firmada</h2>
        {v.tiene_minuta ? <VisorPdf ruta={`/api/cumplimiento/solicitudes/${id}/minuta`} titulo="Minuta" nombreDescarga={`minuta-${id}.pdf`} alto="45vh" /> : <p className="s2-vacio">Sin minuta.</p>}
        <p className="nota">Estado de la minuta: {v.tiene_minuta ? "Emitida" : "Pendiente"}</p></section>
      <section className="tarjeta"><h2>Solicitud de pago</h2>
        <p>Verificación: <span className={`s2-etiqueta ${v.cumple ? "s2-exito" : "s2-error"}`}>{v.cumple ? "Cumple" : "No cumple"}</span></p>
        <p>Cumplimiento {v.porcentaje_cumplimiento} % frente al mínimo de {v.minimo_requerido} %.</p>
        <p className="nota">{v.cumple ? "Se solicitó el pago final." : "Queda como posible incumplimiento: no se solicita el pago."}</p>
        {v.observaciones && <p className="nota">{v.observaciones}</p>}
      </section>
    </div>}
    <p className="nota">Verifica: HU-21-CA-1 · HU-21-CA-2 · Servicios: SRV-05, SRV-07</p>
  </div>;
}
export default function PaginaVerificacion() { return <ProtegidaPorSesion permiso="cumplimiento.verificar"><Contenido /></ProtegidaPorSesion>; }
