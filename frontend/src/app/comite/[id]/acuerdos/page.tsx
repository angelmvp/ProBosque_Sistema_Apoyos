"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";
import { Detalle } from "../../tipos";

/** HU-15 como el mockup HU15b: tres tarjetas de listados y «Autorizar publicación de listados» (emite el acta). */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<Detalle | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [campos, setCampos] = useState<{ campo: string; mensaje: string }[]>([]);
  useEffect(() => { api.obtener<Detalle>(`/api/comite/convocatorias/${id}`).then(setD).catch((e) => setMensaje(e.message)); }, [id]);
  async function autorizar() {
    if (!window.confirm("Se emite el acta del comité: ya no se puede modificar, cambia el estado de las solicitudes y autoriza la publicación de listados. ¿Continuar?")) return;
    setCampos([]);
    try { setD(await api.enviarJson<Detalle>(`/api/comite/convocatorias/${id}/acta/emitir`, undefined, "POST")); setMensaje("Acta emitida: publicación de listados autorizada."); }
    catch (e) { setMensaje((e as Error).message); if (e instanceof ErrorApi) setCampos(e.campos); }
  }
  if (!d) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const emitida = d.acta.estado === "emitida";
  const l = d.listados;
  const tarjeta = (titulo: string, filas: { folio: string; nombre: string; motivo?: string }[]) => <section className="tarjeta">
    <h2>{titulo}</h2><span className="s2-conteo">{filas.length} {filas.length === 1 ? "solicitud" : "solicitudes"}</span>
    {filas.map((x) => <div key={x.folio} className="s2-listado-item">{x.folio} · {x.nombre}{x.motivo ? ` · ${x.motivo}` : ""}</div>)}
  </section>;

  return <div className="sprint2-page">
    <Link href={`/comite/${id}`}>← Aprobación de solicitudes</Link>
    <p className="eyebrow">HU-15 · Rol: Comité de Admisión y Seguimiento (lo registra la Secretaría Técnica) · {d.convocatoria.programa} · {d.convocatoria.titulo}</p>
    <h1>Acuerdos y listados del Comité</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {campos.length > 0 && <div className="s2-mensaje error"><ul>{campos.map((c, n) => <li key={n}>{c.mensaje}</li>)}</ul></div>}
    <div className="s2-listados-comite">
      {tarjeta("Aprobados", l.aprobados)}
      {tarjeta("En lista de espera", l.lista_espera)}
      {tarjeta("No procedentes", l.no_procedentes)}
    </div>
    {!emitida && <div className="acciones s2-acciones-derecha"><button className="s2-boton primario" onClick={autorizar}>Autorizar publicación de listados</button></div>}
    {emitida && <section className="tarjeta s2-dictamen-seccion"><h2>Acta {d.acta.numero_acuerdo}</h2>
      <p className="nota">Publicación de listados autorizada. Aprobadas: {d.resumen.aprobadas} · Monto aprobado {dinero(d.resumen.monto_aprobado)}. El acta es inmutable.</p>
      <VisorPdf ruta={`/api/comite/convocatorias/${id}/acta/archivo`} titulo="Acta del comité" nombreDescarga={`${d.acta.numero_acuerdo}.pdf`} alto="50vh" />
    </section>}
  </div>;
}
export default function PaginaAcuerdosComite() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
