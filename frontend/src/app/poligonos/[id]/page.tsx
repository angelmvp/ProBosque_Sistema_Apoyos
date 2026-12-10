"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

import type { Vertice, Zonas } from "./MapaPredio";
import ValidacionDelegacion, { type Datos, type Poligono } from "./ValidacionDelegacion";

// Leaflet necesita el navegador: el mapa no se genera en el servidor.
const MapaPredio = dynamic(() => import("./MapaPredio"), { ssr: false,
  loading: () => <div className="s2-mapa-predio vacio">Cargando mapa…</div> });

const RADIO_TIERRA_M = 6371008.8;

// Vértices con latitud y longitud numéricas, en metros sobre un plano local (mismo cálculo que el backend).
function aPlano(vertices: Vertice[]) {
  const validos = vertices.map((v, i) => ({ n: i + 1, lat: Number(v.lat), lon: Number(v.lon), ok: v.lat.trim() !== "" && v.lon.trim() !== "" }))
    .filter((v) => v.ok && Number.isFinite(v.lat) && Number.isFinite(v.lon));
  if (!validos.length) return [];
  const lat0 = (validos.reduce((s, v) => s + v.lat, 0) / validos.length) * Math.PI / 180;
  return validos.map((v) => ({ n: v.n, x: RADIO_TIERRA_M * (v.lon * Math.PI / 180) * Math.cos(lat0), y: RADIO_TIERRA_M * (v.lat * Math.PI / 180) }));
}

function superficieHa(puntos: { x: number; y: number }[]) {
  if (puntos.length < 3) return null;
  let doble = 0;
  puntos.forEach((p, i) => { const q = puntos[(i + 1) % puntos.length]; doble += p.x * q.y - q.x * p.y; });
  return Math.abs(doble) / 2 / 10_000;
}

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  // HU-10.5: la Delegación (ve polígonos y los valida, no los captura) entra a la validación.
  const modoDelegacion = tiene("poligonos.validar") && !tiene("poligonos.capturar");
  const [datos, setDatos] = useState<Datos | null>(null);
  const [vertices, setVertices] = useState<Vertice[]>([{ lat: "", lon: "" }, { lat: "", lon: "" }, { lat: "", lon: "" }]);
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState(false);
  const [ajustar, setAjustar] = useState(0);
  const [zonas, setZonas] = useState<Zonas | null>(null);
  const [mostrarMunicipio, setMostrarMunicipio] = useState(true);
  const [mostrarCercana, setMostrarCercana] = useState(true);
  const [terminado, setTerminado] = useState(false);
  const avisar = (texto: string, esError = false) => { setMensaje(texto); setError(esError); };
  useEffect(() => {
    api.obtener<Datos>(`/api/poligonos/solicitudes/${id}`).then((d) => {
      setDatos(d);
      if (d.poligono) setVertices(d.poligono.vertices.map((v) => ({ lat: String(v.lat), lon: String(v.lon) })));
      setAjustar((n) => n + 1);
    }).catch((e) => avisar(e.message, true));
    api.obtener<Zonas>(`/api/poligonos/solicitudes/${id}/zona`).then(setZonas).catch(() => setZonas({ municipio: null, cercana: null }));
  }, [id]);
  const cambiar = (i: number, campo: keyof Vertice, valor: string) =>
    setVertices(vertices.map((v, n) => (n === i ? { ...v, [campo]: valor } : v)));
  // Clic en el mapa: llena la primera fila vacía o agrega un vértice al final.
  const agregarDesdeMapa = (v: Vertice) => setVertices((previos) => {
    const vacia = previos.findIndex((p) => !p.lat.trim() && !p.lon.trim());
    return vacia >= 0 ? previos.map((p, n) => (n === vacia ? v : p)) : [...previos, v];
  });
  const moverDesdeMapa = (i: number, v: Vertice) => setVertices((previos) => previos.map((p, n) => (n === i ? v : p)));
  // Borrar un vértice (✕ en la tabla o clic derecho en el mapa): los demás se renumeran.
  const quitar = (i: number) => setVertices((previos) => previos.filter((_, n) => n !== i));
  async function cargarArchivo(archivo: File | undefined) {
    if (!archivo) return;
    const form = new FormData(); form.append("archivo", archivo);
    try {
      const r = await api.enviarFormulario<{ vertices: { lat: number; lon: number }[] }>("/api/poligonos/coordenadas", form);
      setVertices(r.vertices.map((v) => ({ lat: String(v.lat), lon: String(v.lon) }))); setAjustar((n) => n + 1); avisar(`${r.vertices.length} vértices cargados.`);
    } catch (e) { avisar((e as Error).message, true); }
  }
  async function guardar() {
    try {
      const poligono = await api.enviarJson<Poligono>(`/api/poligonos/solicitudes/${id}`,
        { vertices: vertices.map((v) => ({ lat: Number(v.lat), lon: Number(v.lon) })) }, "PUT");
      setDatos((previo) => previo && { ...previo, poligono });
      if (poligono.elegible) { setMensaje(""); setTerminado(true); window.scrollTo(0, 0); }
      else avisar(`Polígono guardado como NO ELEGIBLE: ${poligono.motivo}`, true);
    } catch (e) { avisar((e as Error).message, true); }
  }
  if (!datos) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  if (modoDelegacion) return <ValidacionDelegacion id={id} datos={datos} zonas={zonas}
    onGuardado={(poligono) => setDatos((previo) => previo && { ...previo, poligono })} />;
  const p = datos.poligono;
  const esperaDelegacion = datos.validacion_activa;
  // Fin del trabajo del técnico de campo (HU-09 y HU-10): sigue el dictamen técnico (HU-11), que hace otra persona.
  if (terminado && p) return <div className="sprint2-page s2-confirmacion">
    <p className="eyebrow">HU-10 · Rol: Técnico de campo · Folio {datos.folio}</p>
    <article className="s2-tarjeta-acuse">
      <span className="s2-etiqueta s2-exito">Polígono levantado</span>
      <h1>{esperaDelegacion ? "En espera de la validación de la Delegación" : "En espera del dictamen técnico"}</h1>
      <p>La visita y el polígono del predio quedaron en el expediente. <strong>Tu trabajo como técnico de campo en esta solicitud terminó.</strong>{" "}
        {esperaDelegacion ? "Sigue la validación del polígono por la Delegación Regional (HU-10.5) y después el dictamen técnico (HU-11). Si la Delegación lo devuelve, lo verás en tu lista de polígonos."
          : "Sigue el dictamen técnico (HU-11), a cargo del técnico dictaminador."}</p>
      <dl className="s2-datos-acuse">
        <div><dt>Folio</dt><dd>{datos.folio}</dd></div>
        <div><dt>Predio</dt><dd>{datos.predio || "—"} · {datos.municipio}</dd></div>
        <div><dt>Superficie calculada</dt><dd>{p.superficie_calculada_ha.toFixed(4)} ha</dd></div>
        <div><dt>Superficie declarada</dt><dd>{p.superficie_declarada_ha ?? "—"} ha{p.diferencia_porcentaje != null && ` (diferencia de ${p.diferencia_porcentaje}%)`}</dd></div>
        <div><dt>Estado del expediente</dt><dd>Polígono registrado · {esperaDelegacion ? "en espera de la validación de la Delegación" : "en espera del dictamen técnico"}</dd></div>
      </dl>
      <div className="acciones">
        <Link className="s2-boton primario" href="/inicio">Regresar al inicio</Link>
        <Link className="s2-boton secundario" href="/visitas">Ver mi cola de visitas</Link>
        <button className="s2-boton secundario" type="button" onClick={() => setTerminado(false)}>Corregir el polígono</button>
      </div>
    </article>
  </div>;
  const calculada = superficieHa(aPlano(vertices));
  return <div className="sprint2-page">
    <Link href="/poligonos">← Polígonos</Link>
    <p className="eyebrow">HU-10 · Rol: Técnico de campo · Folio {datos.folio}</p>
    <h1>Captura del polígono del predio</h1>
    <p className="nota">{datos.programa} · {datos.predio && `${datos.predio} · `}{datos.localidad && `${datos.localidad}, `}{datos.municipio}.
      {datos.minimo_programa_ha != null && ` Superficie mínima del programa: ${datos.minimo_programa_ha} ha.`}</p>
    {mensaje && <p className={`s2-mensaje${error ? " error" : ""}`} role="status">{mensaje}</p>}
    {datos.validacion_activa && p?.validacion.estado === "devuelto" && <p className="s2-mensaje error" role="alert">
      <strong>La Delegación devolvió el polígono{p.validacion.validado_por && ` (${p.validacion.validado_por})`}:</strong> {p.validacion.observaciones} Corrígelo y guárdalo de nuevo.</p>}
    {datos.validacion_activa && p?.validacion.estado === "validado" && <p className="s2-nota">La Delegación ya validó este polígono; si lo corriges, tendrá que validarlo otra vez.</p>}

    <div className="s2-poligono-columnas">
      <section className="tarjeta"><h2>Mapa del predio</h2>
        <p className="s2-nota">Haz clic en el mapa para marcar cada vértice en orden; arrastra un vértice para moverlo y haz clic derecho sobre él para borrarlo. También puedes escribir las coordenadas o cargar un archivo.</p>
        <div className="s2-zona-control">
          {!zonas && <span className="s2-nota">Buscando la zona de la solicitud…</span>}
          {zonas?.cercana?.geometria &&
            <label className="s2-opcion"><input type="checkbox" checked={mostrarCercana} onChange={(e) => setMostrarCercana(e.target.checked)} />
              <span className="s2-zona-muestra cercana" aria-hidden="true" />Zona cercana: {zonas.cercana.tipo} {zonas.cercana.nombre} ({zonas.cercana.detalle})</label>}
          {zonas?.municipio?.geometria &&
            <label className="s2-opcion"><input type="checkbox" checked={mostrarMunicipio} onChange={(e) => setMostrarMunicipio(e.target.checked)} />
              <span className="s2-zona-muestra" aria-hidden="true" />Municipio {zonas.municipio.nombre}</label>}
          {zonas && !zonas.cercana && <span className="s2-nota">No se encontró una zona más precisa con la localidad{datos.localidad ? ` «${datos.localidad}»` : ""} ni con el código postal del predio; el mapa abre en el municipio.</span>}
          {datos.validar_zona && <span className="s2-nota">El polígono debe quedar dentro del municipio.</span>}
        </div>
        <MapaPredio vertices={vertices} zonas={zonas} mostrarMunicipio={mostrarMunicipio} mostrarCercana={mostrarCercana} ajustar={ajustar}
          onAgregar={agregarDesdeMapa} onMover={moverDesdeMapa} onQuitar={quitar} />
        <div className="acciones">
          <button className="s2-boton secundario" type="button" onClick={() => setVertices([...vertices, { lat: "", lon: "" }])}>Agregar vértice</button>
          <button className="s2-boton secundario" type="button" disabled={!vertices.length} onClick={() => setVertices(vertices.slice(0, -1))}>Deshacer</button>
          <button className="s2-boton secundario" type="button" disabled={!vertices.length}
            onClick={() => { if (window.confirm("¿Borrar todos los vértices?")) setVertices([]); }}>Borrar todos</button>
          <label className="s2-boton secundario">Cargar archivo de coordenadas
            <input type="file" accept=".csv,.txt" hidden onChange={(e) => { cargarArchivo(e.target.files?.[0]); e.target.value = ""; }} /></label>
        </div>
      </section>

      <section className="tarjeta"><h2>Vértices</h2>
        <table className="s2-tabla s2-vertices">
          <thead><tr><th>#</th><th>Latitud</th><th>Longitud</th><th><span className="s2-solo-lector">Borrar</span></th></tr></thead>
          <tbody>{vertices.map((v, i) => <tr key={i}><td>{i + 1}</td>
            <td><input aria-label={`Latitud ${i + 1}`} inputMode="decimal" value={v.lat} onChange={(e) => cambiar(i, "lat", e.target.value)} /></td>
            <td><input aria-label={`Longitud ${i + 1}`} inputMode="decimal" value={v.lon} onChange={(e) => cambiar(i, "lon", e.target.value)} /></td>
            <td><button type="button" className="s2-quitar-vertice" aria-label={`Borrar el vértice ${i + 1}`} title="Borrar vértice" onClick={() => quitar(i)}>✕</button></td></tr>)}</tbody>
        </table>
        <div className="s2-superficie"><span>Superficie calculada</span><strong>{calculada != null ? `${calculada.toFixed(4)} ha` : "—"}</strong></div>
        <div className="s2-superficie"><span>Superficie declarada</span><span>{datos.superficie_declarada_ha ?? "—"} ha</span></div>
        {p && <div className="s2-poligono-guardado">
          <span className={`s2-etiqueta ${p.elegible ? "s2-exito" : "s2-error"}`}>{p.elegible ? "Elegible" : "No elegible"}</span>
          <p className="s2-nota">Guardado: {p.superficie_calculada_ha.toFixed(4)} ha
            {p.diferencia_porcentaje != null && ` · diferencia de ${p.diferencia_porcentaje}% frente a la declarada (${p.coincide_con_declarada ? "coincide" : "no coincide"})`}</p>
          {p.motivo && <p className="s2-nota">{p.motivo}</p>}
        </div>}
        <button className="s2-boton primario s2-guardar-poligono" type="button" onClick={guardar}>Guardar polígono</button>
      </section>
    </div>
  </div>;
}
export default function PaginaPoligono() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
