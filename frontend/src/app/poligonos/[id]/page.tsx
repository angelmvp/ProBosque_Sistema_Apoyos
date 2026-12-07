"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Vertice = { lat: string; lon: string };
type Poligono = { vertices: { lat: number; lon: number }[]; superficie_calculada_ha: number; superficie_declarada_ha: number | null;
  diferencia_porcentaje: number | null; coincide_con_declarada: boolean; elegible: boolean; motivo: string };
type Datos = { folio: string; programa: string; superficie_declarada_ha: number | null; minimo_programa_ha: number | null; poligono: Poligono | null };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [datos, setDatos] = useState<Datos | null>(null);
  const [vertices, setVertices] = useState<Vertice[]>([{ lat: "", lon: "" }, { lat: "", lon: "" }, { lat: "", lon: "" }]);
  const [mensaje, setMensaje] = useState("");
  useEffect(() => {
    api.obtener<Datos>(`/api/poligonos/solicitudes/${id}`).then((d) => {
      setDatos(d);
      if (d.poligono) setVertices(d.poligono.vertices.map((v) => ({ lat: String(v.lat), lon: String(v.lon) })));
    }).catch((e) => setMensaje(e.message));
  }, [id]);
  const cambiar = (i: number, campo: keyof Vertice, valor: string) =>
    setVertices(vertices.map((v, n) => (n === i ? { ...v, [campo]: valor } : v)));
  async function cargarArchivo(archivo: File | undefined) {
    if (!archivo) return;
    const form = new FormData(); form.append("archivo", archivo);
    try {
      const r = await api.enviarFormulario<{ vertices: { lat: number; lon: number }[] }>("/api/poligonos/coordenadas", form);
      setVertices(r.vertices.map((v) => ({ lat: String(v.lat), lon: String(v.lon) }))); setMensaje(`${r.vertices.length} vértices cargados.`);
    } catch (e) { setMensaje((e as Error).message); }
  }
  async function guardar() {
    try {
      const poligono = await api.enviarJson<Poligono>(`/api/poligonos/solicitudes/${id}`,
        { vertices: vertices.map((v) => ({ lat: Number(v.lat), lon: Number(v.lon) })) }, "PUT");
      setDatos((previo) => previo && { ...previo, poligono });
      setMensaje(poligono.elegible ? "Polígono guardado." : `Polígono guardado como NO ELEGIBLE: ${poligono.motivo}`);
    } catch (e) { setMensaje((e as Error).message); }
  }
  if (!datos) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const p = datos.poligono;
  return <div className="sprint2-page">
    <Link href="/poligonos">← Polígonos</Link>
    <p className="eyebrow">HU-10 · Rol: técnico de campo</p>
    <h1>Captura del polígono · Folio {datos.folio}</h1>
    <p className="nota">{datos.programa}. Captura manual de coordenadas (sin conexión con sistemas externos).
      {datos.minimo_programa_ha != null && ` Superficie mínima del programa: ${datos.minimo_programa_ha} ha.`}</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <div className="s2-tabla-contenedor"><table className="s2-tabla">
      <thead><tr><th>#</th><th>Latitud</th><th>Longitud</th><th></th></tr></thead>
      <tbody>{vertices.map((v, i) => <tr key={i}><td>{i + 1}</td>
        <td><input aria-label={`Latitud ${i + 1}`} inputMode="decimal" value={v.lat} onChange={(e) => cambiar(i, "lat", e.target.value)} /></td>
        <td><input aria-label={`Longitud ${i + 1}`} inputMode="decimal" value={v.lon} onChange={(e) => cambiar(i, "lon", e.target.value)} /></td>
        <td><button className="s2-boton secundario" type="button" onClick={() => setVertices(vertices.filter((_, n) => n !== i))}>Quitar</button></td></tr>)}</tbody></table></div>
    <div className="acciones">
      <button className="s2-boton secundario" type="button" onClick={() => setVertices([...vertices, { lat: "", lon: "" }])}>Agregar vértice</button>
      <button className="s2-boton secundario" type="button" onClick={() => setVertices(vertices.slice(0, -1))}>Deshacer</button>
      <label className="s2-boton secundario">Cargar archivo de coordenadas
        <input type="file" accept=".csv,.txt" hidden onChange={(e) => cargarArchivo(e.target.files?.[0])} /></label>
    </div>
    <section className="tarjeta"><h2>Resultado</h2>
      <p>Superficie declarada: <strong>{datos.superficie_declarada_ha ?? "—"} ha</strong></p>
      {p ? <>
        <p>Superficie calculada: <strong>{p.superficie_calculada_ha.toFixed(4)} ha</strong>
          {p.diferencia_porcentaje != null && ` (diferencia de ${p.diferencia_porcentaje}% frente a la declarada${p.coincide_con_declarada ? "" : ": no coincide"})`}</p>
        <span className={`s2-etiqueta ${p.elegible ? "s2-exito" : "s2-error"}`}>{p.elegible ? "Elegible" : "No elegible"}</span>
        {p.motivo && <p>{p.motivo}</p>}
      </> : <p className="nota">Guarda el polígono para calcular la superficie.</p>}
    </section>
    <button className="s2-boton primario" onClick={guardar}>Guardar polígono</button>
  </div>;
}
export default function PaginaPoligono() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
