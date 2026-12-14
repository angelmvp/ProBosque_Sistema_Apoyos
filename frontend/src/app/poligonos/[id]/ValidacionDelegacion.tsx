"use client";

// HU-10.5 (corrección del profesor): la Delegación Regional revisa el polígono que levantó el técnico de campo
// y lo valida (pasa al dictamen técnico) o lo devuelve con observaciones. Sin mockup: reutiliza el acomodo
// de la pantalla del polígono (HU10) con el mapa en solo lectura; ver docs/decisiones.md.
import dynamic from "next/dynamic";
import Link from "next/link";
import { useState } from "react";
import { api } from "@/compartido/api";

import DocumentosPredio, { type DocumentoPredio, type Registro } from "./DocumentosPredio";
import type { Zonas } from "./MapaPredio";

const MapaPredio = dynamic(() => import("./MapaPredio"), { ssr: false,
  loading: () => <div className="s2-mapa-predio vacio">Cargando mapa…</div> });

export type EstadoValidacion = "pendiente" | "validado" | "devuelto";
export type Validacion = { estado: EstadoValidacion; zona_correcta: boolean; trazo_correcto: boolean; observaciones: string;
  validado_por: string; validado_en: string | null };
export type Poligono = { vertices: { lat: number; lon: number }[]; superficie_calculada_ha: number; superficie_declarada_ha: number | null;
  diferencia_porcentaje: number | null; coincide_con_declarada: boolean; elegible: boolean; motivo: string;
  capturado_por: string; capturado_en: string | null; validacion: Validacion };
export type Datos = { folio: string; programa: string; municipio: string; localidad: string; predio: string; validar_zona: boolean;
  superficie_declarada_ha: number | null; minimo_programa_ha: number | null; poligono: Poligono | null;
  validacion_activa: boolean; puntos_validacion: Record<"zona_correcta" | "trazo_correcto", string>;
  estado_solicitud: string; dictamen_emitido: boolean;
  // Solo para quien valida (HU-10.5).
  expediente_id?: number | null; registro?: Registro; documentos?: DocumentoPredio[] };

export const ETIQUETA_VALIDACION: Record<EstadoValidacion, [string, string]> = {
  pendiente: ["Por validar", "s2-aviso"], validado: ["Validado", "s2-exito"], devuelto: ["Devuelto al técnico de campo", "s2-error"],
};

const fechaHora = (valor: string | null) => (valor ? new Date(valor).toLocaleString("es-MX", { dateStyle: "short", timeStyle: "short" }) : "—");

export default function ValidacionDelegacion({ id, datos, zonas, onGuardado }: {
  id: string; datos: Datos; zonas: Zonas | null; onGuardado: (p: Poligono) => void;
}) {
  const p = datos.poligono;
  const [zonaCorrecta, setZonaCorrecta] = useState(p?.validacion.estado === "validado" && p.validacion.zona_correcta);
  const [trazoCorrecto, setTrazoCorrecto] = useState(p?.validacion.estado === "validado" && p.validacion.trazo_correcto);
  const [observaciones, setObservaciones] = useState("");
  const [mostrarMunicipio, setMostrarMunicipio] = useState(true);
  const [mostrarCercana, setMostrarCercana] = useState(true);
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState(false);
  const [enviando, setEnviando] = useState(false);
  const vertices = (p?.vertices ?? []).map((v) => ({ lat: String(v.lat), lon: String(v.lon) }));
  const puedeDecidir = datos.validacion_activa && !!p && p.elegible && datos.estado_solicitud === "recibida" && !datos.dictamen_emitido;

  async function decidir(decision: "validar" | "devolver") {
    if (decision === "devolver" && !observaciones.trim()) { setMensaje("Escribe qué debe corregir el técnico de campo."); setError(true); return; }
    setEnviando(true);
    try {
      const poligono = await api.enviarJson<Poligono>(`/api/poligonos/solicitudes/${id}/validacion`,
        { decision, zona_correcta: zonaCorrecta, trazo_correcto: trazoCorrecto, observaciones });
      onGuardado(poligono);
      setObservaciones("");
      setError(false);
      setMensaje(decision === "validar" ? "Polígono validado. Pasa al dictamen técnico (HU-11)."
        : "Polígono devuelto al técnico de campo con tus observaciones.");
      window.scrollTo(0, 0);
    } catch (e) { setMensaje((e as Error).message); setError(true); }
    finally { setEnviando(false); }
  }

  return <div className="sprint2-page s2-dictamen-ancha">
    <Link href="/poligonos">← Polígonos</Link>
    <p className="eyebrow">HU-10.5 · Rol: Delegación Regional Forestal · Folio {datos.folio}</p>
    <h1>Validación del polígono del predio</h1>
    <p className="nota">{datos.programa} · {datos.predio && `${datos.predio} · `}{datos.localidad && `${datos.localidad}, `}{datos.municipio}.</p>
    {datos.expediente_id && <div className="acciones">
      <Link className="s2-boton secundario" href={`/expedientes/${datos.expediente_id}?volver=/poligonos/${id}`}>Ver expediente</Link></div>}
    {mensaje && <p className={`s2-mensaje${error ? " error" : ""}`} role="status">{mensaje}</p>}

    <div className="s2-poligono-columnas">
      <section className="tarjeta"><h2>Mapa del predio</h2>
        <div className="s2-zona-control">
          {!zonas && <span className="s2-nota">Buscando la zona de la solicitud…</span>}
          {zonas?.cercana?.geometria &&
            <label className="s2-opcion"><input type="checkbox" checked={mostrarCercana} onChange={(e) => setMostrarCercana(e.target.checked)} />
              <span className="s2-zona-muestra cercana" aria-hidden="true" />Zona cercana: {zonas.cercana.tipo} {zonas.cercana.nombre} ({zonas.cercana.detalle})</label>}
          {zonas?.municipio?.geometria &&
            <label className="s2-opcion"><input type="checkbox" checked={mostrarMunicipio} onChange={(e) => setMostrarMunicipio(e.target.checked)} />
              <span className="s2-zona-muestra" aria-hidden="true" />Municipio {zonas.municipio.nombre}</label>}
        </div>
        {p ? <MapaPredio vertices={vertices} zonas={zonas} mostrarMunicipio={mostrarMunicipio} mostrarCercana={mostrarCercana} ajustar={1} soloLectura />
          : <p className="s2-vacio">El técnico de campo todavía no levanta el polígono de esta solicitud.</p>}
      </section>

      <section className="tarjeta"><h2>Validación de la Delegación</h2>
        {p && <dl className="s2-datos-acuse">
          <div><dt>Levantado por</dt><dd>{p.capturado_por || "—"} · {fechaHora(p.capturado_en)}</dd></div>
          <div><dt>Superficie calculada</dt><dd>{p.superficie_calculada_ha.toFixed(4)} ha</dd></div>
          <div><dt>Superficie declarada</dt><dd>{p.superficie_declarada_ha ?? "—"} ha{p.diferencia_porcentaje != null && ` (diferencia de ${p.diferencia_porcentaje}%)`}</dd></div>
          <div><dt>Vértices</dt><dd>{p.vertices.length}</dd></div>
          {datos.validacion_activa && <div><dt>Estado</dt><dd>
            <span className={`s2-etiqueta ${ETIQUETA_VALIDACION[p.validacion.estado][1]}`}>{ETIQUETA_VALIDACION[p.validacion.estado][0]}</span>
            {p.validacion.validado_por && p.validacion.estado !== "pendiente" && ` · ${p.validacion.validado_por}, ${fechaHora(p.validacion.validado_en)}`}</dd></div>}
          {p.validacion.observaciones && <div><dt>Observaciones</dt><dd>{p.validacion.observaciones}</dd></div>}
        </dl>}
        {p && !p.elegible && <p className="s2-mensaje error">El polígono no es elegible: {p.motivo} El técnico de campo debe corregirlo.</p>}
        {!datos.validacion_activa && <p className="s2-nota">La validación de la Delegación está desactivada: el polígono pasa directo al dictamen técnico.</p>}
        {datos.dictamen_emitido && <p className="s2-nota">El dictamen técnico ya se emitió; el polígono ya no se valida.</p>}
        {p?.validacion.estado === "devuelto" && <p className="s2-nota">En espera de que el técnico de campo corrija el polígono. Al guardarlo vuelve aquí para validarlo.</p>}
        {puedeDecidir && p && p.validacion.estado !== "devuelto" && <form className="formulario" onSubmit={(e) => e.preventDefault()}>
          <p className="s2-nota">Revisa en el mapa y confirma los dos puntos para validar. Si alguno no se cumple, devuélvelo al técnico de campo con tus observaciones.</p>
          <label className="s2-check s2-checklist-recepcion"><input type="checkbox" checked={zonaCorrecta} onChange={(e) => setZonaCorrecta(e.target.checked)} /> {datos.puntos_validacion.zona_correcta}</label>
          <label className="s2-check s2-checklist-recepcion"><input type="checkbox" checked={trazoCorrecto} onChange={(e) => setTrazoCorrecto(e.target.checked)} /> {datos.puntos_validacion.trazo_correcto}</label>
          <label>Observaciones (obligatorias al devolver)<textarea rows={3} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} /></label>
          <div className="acciones">
            <button className="s2-boton primario" type="button" disabled={enviando || !zonaCorrecta || !trazoCorrecto} onClick={() => void decidir("validar")}>Validar polígono</button>
            <button className="s2-boton secundario" type="button" disabled={enviando} onClick={() => void decidir("devolver")}>Devolver al técnico de campo</button>
          </div>
        </form>}
      </section>
    </div>

    {datos.registro && <DocumentosPredio registro={datos.registro} documentos={datos.documentos ?? []} />}
  </div>;
}
