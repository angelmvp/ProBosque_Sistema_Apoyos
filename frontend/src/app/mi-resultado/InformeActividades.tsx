"use client";

import { FormEvent, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";

type Contrato = { programa_clave: string; estado: string; estado_solicitud: string; actividades: string; fecha_fin: string | null };
type Informe = { extemporaneo: boolean; evidencias: number; entregado_en: string };

/** HU-20 (mockup HU20 «Informe de actividades»): por corrección de la prueba manual se entrega desde «Mi resultado»,
 *  al final de la página, y no desde «Mi contrato». Solo Capturando Carbono con contrato firmado. */
export function InformeActividades({ solicitudId, folio }: { solicitudId: number; folio: string }) {
  const [c, setC] = useState<Contrato | null>(null);
  const [informe, setInforme] = useState<Informe | null>(null);
  const [mensaje, setMensaje] = useState("");
  const cargar = async () => {
    const contrato = await api.obtener<Contrato>(`/api/contratos/mio/${solicitudId}`).catch(() => null);
    setC(contrato);
    if (contrato?.programa_clave === "capturando_carbono") {
      setInforme(await api.obtener<Informe>(`/api/solicitudes/${solicitudId}/informe-final`).catch(() => null));
    }
  };
  useEffect(() => { void cargar(); }, [solicitudId]);
  async function entregar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const f = evento.currentTarget.elements;
    const doc = (f.namedItem("informe") as HTMLInputElement).files?.[0];
    const evid = (f.namedItem("evidencias") as HTMLInputElement).files;
    if (!doc || !evid?.length) return setMensaje("Adjunta el informe en PDF y al menos una evidencia.");
    const form = new FormData(); form.append("informe", doc);
    Array.from(evid).forEach((e) => form.append("evidencias", e));
    try { await api.enviarFormulario(`/api/solicitudes/${solicitudId}/informe-final`, form); setMensaje("Informe de actividades entregado."); await cargar(); }
    catch (e) { setMensaje(e instanceof ErrorApi ? e.message : (e as Error).message); }
  }
  if (!c || c.programa_clave !== "capturando_carbono" || c.estado !== "firmado") return null;
  return <section className="s2-tarjeta-consulta"><h2>Subir informe de actividades</h2>
    <p className="eyebrow">HU-20 · Rol: Beneficiario · Folio {folio}</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {informe ? <p>Informe entregado el {fechaCorta(informe.entregado_en)} con {informe.evidencias} evidencia(s).{informe.extemporaneo && " Se recibió fuera de plazo (extemporáneo)."}</p> :
      c.estado_solicitud !== "contratada" ? <p className="nota">El informe ya no está disponible para esta solicitud.</p> :
      <form className="formulario" onSubmit={entregar}>
        <label className="s2-campo">Periodo que se reporta<input readOnly value={c.fecha_fin ? "Hasta " + fechaCorta(c.fecha_fin) : ""} /></label>
        <label className="s2-campo">Actividades realizadas (comprometidas en el contrato)<textarea readOnly rows={3} value={c.actividades} /></label>
        <label className="s2-campo">Informe final, FO-PB-509-A (PDF)<input name="informe" type="file" accept="application/pdf" /></label>
        <label className="s2-campo">Evidencia fotográfica<input name="evidencias" type="file" multiple /></label>
        <button className="s2-boton primario" type="submit">Enviar informe</button>
        <p className="nota">Verifica: HU-20-CA-1 · HU-20-CA-2 · Servicios: SRV-04, SRV-06</p></form>}
  </section>;
}
