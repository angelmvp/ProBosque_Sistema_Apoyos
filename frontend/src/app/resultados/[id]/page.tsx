"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { VisorPdf } from "@/compartido/VisorPdf";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { ResultadoPublicado } from "../ResultadoPublicado";
import { TablaResultados } from "../TablaResultados";
import { Conteos, FilaResultado, LISTADOS } from "../tipos";

type Estado = {
  convocatoria: { id: number; titulo: string; programa: string }; acta_emitida: boolean; numero_acuerdo: string;
  publicado: boolean; aprobadas: number; nota: string;
};
type Previa = { listados: string[]; conteos: Conteos; items: FilaResultado[] };
const TODOS = LISTADOS.map((l) => l.clave as string);

/** HU-16 como el mockup HU16: vista previa de la lista pública a la izquierda y «Publicar» a la derecha.
 *  Ya publicada, se ve como la consulta pública (HU16b). */
export default function PaginaResultadosConvocatoria() {
  const { id } = useParams<{ id: string }>();
  const { tiene, cargando } = useSesion();
  const puede = tiene("resultados.publicar");
  const [estado, setEstado] = useState<Estado | null>(null);
  const [cargado, setCargado] = useState(false);
  const [elegidos, setElegidos] = useState<string[]>(TODOS);
  const [previa, setPrevia] = useState<Previa | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState(false);

  const cargar = useCallback(async () => {
    if (!puede) { setCargado(true); return; }
    try { setEstado(await api.obtener<Estado>(`/api/resultados/convocatorias/${id}`)); } catch { setEstado(null); }
    setCargado(true);
  }, [puede, id]);
  useEffect(() => { if (!cargando) void cargar(); }, [cargando, cargar]);

  const llamar = useCallback(async (ruta: "vista-previa" | "publicar", listados: string[], ok: string) => {
    setMensaje(""); setError(false);
    try {
      const r = await api.enviarJson<Previa | Estado>(`/api/resultados/convocatorias/${id}/${ruta}`, { listados });
      if (ruta === "vista-previa") setPrevia(r as Previa); else { setMensaje(ok); await cargar(); }
    } catch (e) {
      setError(true);
      setMensaje(e instanceof ErrorApi && e.campos.length ? e.campos.map((c) => c.mensaje).join(" ") : (e as Error).message);
    }
  }, [id, cargar]);
  // El mockup muestra la vista previa desde que se abre la pantalla.
  useEffect(() => { if (estado && !estado.publicado && elegidos.length) void llamar("vista-previa", elegidos, ""); }, [estado, elegidos, llamar]);

  if (cargando || !cargado) return <p>Cargando…</p>;

  if (!puede || !estado || estado.publicado) return <div className="sprint2-page">
    <Link href="/resultados">← Resultados</Link>
    <p className="eyebrow">HU-16 · Consulta pública</p>
    <h1>Resultados de la convocatoria</h1>
    {mensaje && <p className={`s2-mensaje${error ? " error" : ""}`} role="status">{mensaje}</p>}
    <ResultadoPublicado id={Number(id)} tablaAbierta={puede} />
  </div>;

  const alternar = (clave: string) => { setPrevia(null); setElegidos(elegidos.includes(clave) ? elegidos.filter((x) => x !== clave) : [...elegidos, clave]); };
  return <div className="sprint2-page">
    <Link href="/resultados">← Resultados</Link>
    <p className="eyebrow">HU-16 · Rol: Dirección de Restauración</p>
    <h1>Publicación de resultados</h1>
    {mensaje && <p className={`s2-mensaje${error ? " error" : ""}`} role="status">{mensaje}</p>}
    <div className="s2-prelacion-columnas">
      <section className="tarjeta"><h2>Vista previa de la lista pública</h2>
        {!elegidos.length ? <p className="s2-vacio">Elige al menos un listado.</p>
          : !previa ? <p>Cargando…</p> : <>
            <TablaResultados filas={previa.items} listados={previa.listados} />
            {/* Pedido del equipo: el PDF ya armado, tal como se publicará, debajo de la tabla. */}
            <h3>PDF que se publicará</h3>
            <VisorPdf ruta={`/api/resultados/convocatorias/${id}/vista-previa/pdf?${previa.listados.map((l) => `listados=${l}`).join("&")}`}
              titulo="Vista previa del PDF de resultados" nombreDescarga={`resultados-${id}-vista-previa.pdf`} alto="60vh" />
          </>}
      </section>
      <section className="tarjeta"><h2>Publicar</h2>
        <p className="s2-nota-mockup">{estado.nota}</p>
        <p>Convocatoria: {estado.convocatoria.programa} · {estado.convocatoria.titulo}<br />Solicitudes aprobadas: {estado.aprobadas}<br />Acta: {estado.numero_acuerdo}</p>
        <fieldset className="s2-campo-grupo"><legend>Listados a publicar</legend>
          <div className="s2-opciones">{LISTADOS.map((l) => <label key={l.clave} className="s2-opcion">
            <input type="checkbox" checked={elegidos.includes(l.clave)} onChange={() => alternar(l.clave)} /> {l.titulo}</label>)}</div>
        </fieldset>
        <p className="s2-nota">Los resultados se publican una sola vez y no se pueden editar.</p>
        <div className="acciones s2-acciones-cierre">
          <button className="s2-boton secundario" disabled={!elegidos.length} onClick={() => llamar("vista-previa", elegidos, "")}>Vista previa</button>
          <button className="s2-boton primario" disabled={!elegidos.length} onClick={() => {
            if (window.confirm("Se publicarán los listados elegidos y no se podrán modificar. ¿Publicar?")) void llamar("publicar", elegidos, "Resultados publicados."); }}>Publicar resultados</button>
        </div>
      </section>
    </div>
  </div>;
}
