"use client";

import { FormEvent, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { RanurasFotos } from "@/compartido/RanurasFotos";
import { VisorPdf } from "@/compartido/VisorPdf";

type Contrato = { programa_clave: string; estado: string; estado_solicitud: string; actividades: string; fecha_fin: string | null };
type Foto = { id: number; nombre: string; tipo_mime: string };
type Informe = { extemporaneo: boolean; evidencias: number; entregado_en: string; archivo_id: number; fotos: Foto[] };

const MAX_FOTOS = 3; // mockup HU20: Foto 1, Foto 2, Foto 3 (+ Agregar); mínimo una, máximo tres (pedido del equipo)

/** Vista previa del PDF elegido, antes de enviarlo. */
function VistaPreviaPdf({ archivo }: { archivo: File }) {
  const [url, setUrl] = useState("");
  useEffect(() => { const u = URL.createObjectURL(archivo); setUrl(u); return () => URL.revokeObjectURL(u); }, [archivo]);
  return url ? <div className="s2-visor"><iframe className="s2-visor-acuse" title="Vista previa del informe" src={url} style={{ minHeight: "60vh" }} /></div> : null;
}

/** HU-20 (mockup HU20 «Informe de actividades»): por corrección de la prueba manual se entrega desde «Mi resultado»,
 *  en la columna derecha, con el visor del informe. Solo Capturando Carbono con contrato firmado.
 *  `alMostrar` avisa a la página si la sección aplica, para acomodar las dos columnas. */
export function InformeActividades({ solicitudId, folio, alMostrar }:
  { solicitudId: number; folio: string; alMostrar?: (aplica: boolean) => void }) {
  const [c, setC] = useState<Contrato | null>(null);
  const [informe, setInforme] = useState<Informe | null>(null);
  const [pdf, setPdf] = useState<File | null>(null);
  const [fotos, setFotos] = useState<File[]>([]);
  const [mensaje, setMensaje] = useState("");
  const [enviando, setEnviando] = useState(false);
  const cargar = async () => {
    const contrato = await api.obtener<Contrato>(`/api/contratos/mio/${solicitudId}`).catch(() => null);
    setC(contrato);
    const aplica = contrato?.programa_clave === "capturando_carbono" && contrato.estado === "firmado";
    alMostrar?.(aplica);
    if (aplica) setInforme(await api.obtener<Informe>(`/api/solicitudes/${solicitudId}/informe-final`).catch(() => null));
  };
  useEffect(() => { void cargar(); }, [solicitudId]);

  function agregarFotos(nuevas: File[], sobrantes: number) {
    setMensaje(sobrantes ? `Solo se pueden agregar ${MAX_FOTOS} fotos; las demás no se tomaron.` : "");
    setFotos([...fotos, ...nuevas]);
  }
  async function entregar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    if (!pdf) return setMensaje("Adjunta el informe final en PDF.");
    if (!fotos.length) return setMensaje("Agrega al menos una foto de evidencia.");
    const form = new FormData(); form.append("informe", pdf);
    fotos.forEach((f) => form.append("evidencias", f));
    setEnviando(true);
    try {
      await api.enviarFormulario(`/api/solicitudes/${solicitudId}/informe-final`, form);
      setMensaje("Informe de actividades entregado."); setPdf(null); setFotos([]); await cargar();
    } catch (e) { setMensaje(e instanceof ErrorApi ? e.message : (e as Error).message); }
    finally { setEnviando(false); }
  }
  if (!c || c.programa_clave !== "capturando_carbono" || c.estado !== "firmado") return null;
  const archivos = `/api/solicitudes/${solicitudId}/informe-final/archivos`;
  return <div className="s2-informe-columna">
    <section className="s2-tarjeta-consulta">
      <p className="eyebrow">HU-20 · Rol: Beneficiario · Folio {folio}</p>
      <h2>Subir informe de actividades</h2>
      {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
      {informe ? <>
        <p>Informe entregado el {fechaCorta(informe.entregado_en)} con {informe.evidencias} evidencia(s).
          {informe.extemporaneo && " Se recibió fuera de plazo (extemporáneo)."}</p>
        <span className="s2-etiqueta-campo">Evidencia fotográfica</span>
        <RanurasFotos maximo={MAX_FOTOS} enlazar
          fotos={informe.fotos.map((f) => ({ clave: f.id, nombre: f.nombre, src: `${archivos}/${f.id}` }))} />
      </> : c.estado_solicitud !== "contratada" ? <p className="nota">El informe ya no está disponible para esta solicitud.</p> :
        <form className="formulario" onSubmit={entregar}>
          <label className="s2-campo">Periodo que se reporta<input readOnly value={c.fecha_fin ? "Hasta " + fechaCorta(c.fecha_fin) : ""} /></label>
          <label className="s2-campo">Actividades realizadas (comprometidas en el contrato)<textarea readOnly rows={3} value={c.actividades} /></label>
          <label className="s2-campo">Informe final, FO-PB-509-A (PDF)
            <input type="file" accept="application/pdf" onChange={(e) => setPdf(e.target.files?.[0] ?? null)} /></label>
          <span className="s2-etiqueta-campo">Evidencia fotográfica (de 1 a {MAX_FOTOS} fotos, JPG o PNG)</span>
          <RanurasFotos maximo={MAX_FOTOS} alAgregar={agregarFotos} alQuitar={(i) => setFotos(fotos.filter((_, j) => j !== i))}
            fotos={fotos.map((f, i) => ({ clave: `${i}-${f.name}-${f.lastModified}`, nombre: f.name, archivo: f }))} />
          <button className="s2-boton primario" type="submit" disabled={enviando}>{enviando ? "Enviando…" : "Enviar informe"}</button>
          <p className="nota">Verifica: HU-20-CA-1 · HU-20-CA-2 · Servicios: SRV-04, SRV-06</p>
        </form>}
    </section>
    <section className="s2-tarjeta-consulta">
      <strong>{informe ? "Informe entregado" : "Vista previa del informe"}</strong>
      {informe ? <VisorPdf ruta={`${archivos}/${informe.archivo_id}`} titulo="Informe de actividades"
        nombreDescarga={`informe-final-${folio}.pdf`} alto="60vh" />
        : pdf ? <VistaPreviaPdf archivo={pdf} />
        : <p className="nota">Elige el informe en PDF para verlo aquí antes de enviarlo.</p>}
    </section>
  </div>;
}
