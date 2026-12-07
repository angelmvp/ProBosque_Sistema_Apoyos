"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { VisorPdf } from "@/compartido/VisorPdf";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { TablaResultados } from "../TablaResultados";
import { Conteos, FilaResultado, LISTADOS, ResultadoPublico } from "../tipos";

type Estado = {
  convocatoria: { id: number; titulo: string; programa: string }; acta_emitida: boolean; numero_acuerdo: string;
  publicado: boolean; aprobadas: number; nota: string;
};
type Previa = { listados: string[]; conteos: Conteos; items: FilaResultado[] };

/** HU-16: resultados de una convocatoria. Público si ya se publicaron; con permiso, panel para publicar. */
export default function PaginaResultadosConvocatoria() {
  const { id } = useParams<{ id: string }>();
  const { tiene, cargando } = useSesion();
  const puede = tiene("resultados.publicar");
  const [publico, setPublico] = useState<ResultadoPublico | null>(null);
  const [estado, setEstado] = useState<Estado | null>(null);
  const [cargado, setCargado] = useState(false);
  const [elegidos, setElegidos] = useState<string[]>(["aprobados", "lista_espera", "no_procedentes"]);
  const [previa, setPrevia] = useState<Previa | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState(false);

  const cargar = useCallback(async () => {
    try { setPublico(await api.obtener<ResultadoPublico>(`/api/publico/resultados/${id}`)); }
    catch { setPublico(null); }
    setCargado(true);
  }, [id]);
  useEffect(() => { void cargar(); }, [cargar]);
  useEffect(() => {
    if (!puede) return;
    api.obtener<Estado>(`/api/resultados/convocatorias/${id}`).then(setEstado).catch(() => setEstado(null));
  }, [puede, id, publico]);

  const alternar = (clave: string) => { setPrevia(null); setElegidos(elegidos.includes(clave) ? elegidos.filter((x) => x !== clave) : [...elegidos, clave]); };
  async function llamar(ruta: string, ok: string) {
    setMensaje(""); setError(false);
    try {
      const r = await api.enviarJson<Previa | Estado>(`/api/resultados/convocatorias/${id}/${ruta}`, { listados: elegidos });
      if (ruta === "vista-previa") setPrevia(r as Previa); else { setPrevia(null); await cargar(); }
      setMensaje(ok);
    } catch (e) {
      setError(true);
      setMensaje(e instanceof ErrorApi && e.campos.length ? e.campos.map((c) => c.mensaje).join(" ") : (e as Error).message);
    }
  }
  if (cargando || !cargado) return <p>Cargando…</p>;

  if (publico) return <div className="sprint2-page">
    <Link href="/resultados">← Resultados</Link>
    <p className="eyebrow">HU-16 · MK-16-2 · Consulta pública</p>
    <h1>Resultados de la convocatoria</h1>
    <p className="nota">{publico.convocatoria.programa} · {publico.convocatoria.titulo} · Fecha de emisión {fechaCorta(publico.fecha_emision)}</p>
    <p className="nota">{publico.nota}</p>
    {LISTADOS.filter((l) => publico.listados.includes(l.clave)).map((l) => <section className="tarjeta" key={l.clave}>
      <h2>{l.titulo} ({publico.conteos[l.clave]})</h2>
      <TablaResultados filas={publico.items.filter((i) => i.listado === l.clave)} />
    </section>)}
    <section className="tarjeta"><h2>Documento</h2>
      <VisorPdf ruta={`/api/publico/resultados/${id}/pdf`} titulo="Resultados de la convocatoria" nombreDescarga={`resultados-${id}.pdf`} alto="50vh" />
    </section>
  </div>;

  if (!puede || !estado) return <div className="sprint2-page"><Link href="/resultados">← Resultados</Link>
    <h1>Resultados de la convocatoria</h1><p className="aviso">Los resultados de esta convocatoria todavía no se han publicado.</p></div>;

  return <div className="sprint2-page">
    <Link href="/resultados">← Resultados</Link>
    <p className="eyebrow">HU-16 · Rol: Dirección de programa</p>
    <h1>Publicación de resultados</h1>
    {mensaje && <p className={`s2-mensaje${error ? " error" : ""}`} role="status">{mensaje}</p>}
    <div className="dos-columnas">
      <section className="tarjeta"><h2>Vista previa de la lista pública</h2>
        {!previa ? <p className="s2-vacio">Elige los listados y pulsa «Vista previa».</p> :
          LISTADOS.filter((l) => previa.listados.includes(l.clave)).map((l) => <div key={l.clave}>
            <h3>{l.titulo} ({previa.conteos[l.clave]})</h3>
            <TablaResultados filas={previa.items.filter((i) => i.listado === l.clave)} /></div>)}
      </section>
      <section className="tarjeta"><h2>Publicar</h2>
        <p className="nota">{estado.nota}</p>
        <p>Convocatoria: {estado.convocatoria.programa} · {estado.convocatoria.titulo}<br />Solicitudes aprobadas: {estado.aprobadas}<br />Acta: {estado.numero_acuerdo}</p>
        <fieldset><legend>Listados a publicar</legend>
          {LISTADOS.map((l) => <label key={l.clave}><input type="checkbox" checked={elegidos.includes(l.clave)} onChange={() => alternar(l.clave)} /> {l.titulo}</label>)}
        </fieldset>
        <p className="nota">Los resultados se publican una sola vez y no se pueden editar.</p>
        <div className="acciones">
          <button className="s2-boton secundario" disabled={!elegidos.length} onClick={() => llamar("vista-previa", "Vista previa generada.")}>Vista previa</button>
          <button className="s2-boton primario" disabled={!elegidos.length} onClick={() => {
            if (window.confirm("Se publicarán los listados elegidos y no se podrán modificar. ¿Publicar?")) void llamar("publicar", "Resultados publicados."); }}>Publicar resultados</button>
        </div>
      </section>
    </div>
  </div>;
}
