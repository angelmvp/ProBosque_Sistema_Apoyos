"use client";

// BORRADOR PROVISIONAL (2026-12-14): no hay mockup aprobado del estudio técnico por tercero de RHF; ver
// «Estudio técnico RHF (borrador sin mockup)» en docs/decisiones.md. Sube el PDF y el técnico lo revisa.
import { useCallback, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Solicitud = { solicitud_id: number; folio: string; municipio: string };
type Estudio = { id: number; responsable: string; fecha_estudio: string; resumen: string; estado: string;
  observaciones_tecnico: string };

const ESTADO: Record<string, string> = { pendiente_direccion: "Pendiente de validación de Dirección", pendiente: "Pendiente de revisión", aprobado: "Aprobado por el técnico", observado: "Devuelto con observaciones" };

function Contenido() {
  const { tiene } = useSesion();
  const puedeSubir = tiene("estudios.subir"), puedeRevisar = tiene("estudios.revisar"), puedeValidar = tiene("estudios.validar");
  const [solicitudes, setSolicitudes] = useState<Solicitud[]>([]);
  const [solicitud, setSolicitud] = useState<number | null>(null);
  const [estudios, setEstudios] = useState<Estudio[]>([]);
  const [responsable, setResponsable] = useState("");
  const [fecha, setFecha] = useState("");
  const [resumen, setResumen] = useState("");
  const [pdf, setPdf] = useState<File | null>(null);
  const [vista, setVista] = useState("");
  const [abierto, setAbierto] = useState<number | null>(null);
  const [obs, setObs] = useState<Record<number, string>>({});
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    api.obtener<{ solicitudes: Solicitud[] }>("/api/estudios-tecnicos/solicitudes").then((r) => {
      setSolicitudes(r.solicitudes); if (r.solicitudes.length) setSolicitud(r.solicitudes[0].solicitud_id);
    }).catch(() => setError("No se pudieron cargar las solicitudes de RHF."));
  }, []);

  const cargar = useCallback(() => {
    if (solicitud === null) return;
    api.obtener<{ estudios: Estudio[] }>(`/api/estudios-tecnicos/solicitud/${solicitud}`)
      .then((r) => setEstudios(r.estudios)).catch(() => setEstudios([]));
  }, [solicitud]);
  useEffect(() => { setAbierto(null); cargar(); }, [cargar]);

  const elegir = (f: File | undefined) => {
    setError(""); if (vista) URL.revokeObjectURL(vista);
    if (!f) { setPdf(null); return setVista(""); }
    if (f.type !== "application/pdf") { setPdf(null); setVista(""); return setError("El estudio debe ser un archivo PDF."); }
    setPdf(f); setVista(URL.createObjectURL(f));
  };
  const fallo = (e: unknown) => setError(e instanceof ErrorApi ? e.message : "No se pudo completar la acción.");

  const subir = () => {
    if (solicitud === null || !pdf) return;
    setError(""); setMensaje("");
    const form = new FormData();
    form.append("responsable", responsable); form.append("fecha_estudio", fecha);
    form.append("resumen", resumen); form.append("archivo", pdf);
    api.enviarFormulario(`/api/estudios-tecnicos/solicitud/${solicitud}`, form).then(() => {
      setMensaje("Estudio subido. Queda pendiente de revisión del técnico.");
      setResponsable(""); setFecha(""); setResumen(""); elegir(undefined); cargar();
    }).catch(fallo);
  };
  const validar = (id: number) => {
    setError(""); setMensaje("");
    api.enviarJson(`/api/estudios-tecnicos/${id}/validar`, {})
      .then(() => { setMensaje("Estudio validado por Dirección y enviado al técnico."); cargar(); }).catch(fallo);
  };
  const datosDePrueba = () => {
    setResponsable("Consultora Forestal del Valle, S.A. de C.V.");
    setFecha(new Date().toISOString().slice(0, 10));
    setResumen("Datos de prueba: predio apto para restauración; se recomiendan obras de conservación de suelo y reforestación con especies nativas.");
    const pdfPrueba = "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
      + "3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 144]>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF";
    elegir(new File([pdfPrueba], "estudio-tecnico-prueba.pdf", { type: "application/pdf" }));
  };
  const revisar = (id: number, aprobado: boolean) => {
    setError(""); setMensaje("");
    api.enviarJson(`/api/estudios-tecnicos/${id}/revision`, { aprobado, observaciones: obs[id] ?? "" })
      .then(() => { setMensaje(aprobado ? "Estudio aprobado." : "Estudio devuelto."); cargar(); }).catch(fallo);
  };

  return <div className="sprint2-page">
    <p className="eyebrow">RHF estudio tecnico</p>
    <h1>Estudio técnico</h1>
    <label className="s2-campo">Solicitud
      <select value={solicitud ?? ""} onChange={(e) => setSolicitud(Number(e.target.value))}>
        {solicitudes.map((s) => <option key={s.solicitud_id} value={s.solicitud_id}>{s.folio} · {s.municipio}</option>)}
      </select></label>
    {error && <p role="alert" className="s2-etiqueta s2-aviso">{error}</p>}
    {mensaje && <p role="status" className="s2-etiqueta s2-exito">{mensaje}</p>}

    {!solicitudes.length && !error && <p className="s2-vacio">No hay solicitudes de RHF con contrato firmado.</p>}
    {puedeSubir && !!solicitudes.length && <><h2>Subir estudio</h2>
    <div className="s2-tabla-contenedor">
      <label className="s2-campo">Persona o empresa responsable del estudio
        <input type="text" value={responsable} onChange={(e) => setResponsable(e.target.value)} /></label>
      <label className="s2-campo">Fecha del estudio
        <input type="date" value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
      <label className="s2-campo">Resumen o conclusiones
        <textarea rows={3} value={resumen} onChange={(e) => setResumen(e.target.value)} /></label>
      <label className="s2-campo">Estudio técnico (PDF)
        <input type="file" accept="application/pdf" onChange={(e) => elegir(e.target.files?.[0])} /></label>
      {vista && <VisorPdf ruta={vista} titulo="Vista previa" nombreDescarga={pdf?.name ?? "estudio.pdf"} alto="50vh" recargar={false} />}
      <div className="acciones">
        <button className="s2-boton secundario" onClick={datosDePrueba}>Llenar con datos de prueba</button>
        <button className="s2-boton primario" disabled={!(solicitud && responsable.trim() && fecha && pdf)} onClick={subir}>Subir estudio</button>
      </div>
    </div></>}

    <h2>Estudios de la solicitud</h2>
    {!estudios.length ? <p className="s2-vacio">Aún no hay estudios subidos.</p> : estudios.map((e) => <div key={e.id} className="s2-tabla-contenedor">
      <p><strong>{e.responsable}</strong> · {e.fecha_estudio} · <span className="s2-etiqueta">{ESTADO[e.estado] ?? e.estado}</span></p>
      {e.resumen && <p>{e.resumen}</p>}
      {e.observaciones_tecnico && <p>Observaciones del técnico: {e.observaciones_tecnico}</p>}
      <div className="acciones">
        <button className="s2-boton secundario" onClick={() => setAbierto(abierto === e.id ? null : e.id)}>{abierto === e.id ? "Ocultar PDF" : "Ver PDF"}</button>
        {puedeValidar && e.estado === "pendiente_direccion" &&
          <button className="s2-boton primario" onClick={() => validar(e.id)}>Validar y enviar al técnico</button>}
      </div>
      {abierto === e.id && <VisorPdf ruta={`/api/estudios-tecnicos/${e.id}/archivo`} titulo="Estudio técnico" nombreDescarga={`estudio-${e.id}.pdf`} alto="60vh" />}
      {puedeRevisar && e.estado === "pendiente" && <div>
        <label className="s2-campo">Observaciones del técnico (obligatorias para devolver)
          <textarea rows={2} value={obs[e.id] ?? ""} onChange={(x) => setObs({ ...obs, [e.id]: x.target.value })} /></label>
        <div className="acciones">
          <button className="s2-boton secundario" onClick={() => revisar(e.id, false)}>Devolver</button>
          <button className="s2-boton primario" onClick={() => revisar(e.id, true)}>Aprobar</button>
        </div>
      </div>}
    </div>)}
  </div>;
}
export default function PaginaEstudioTecnicoRhf() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
