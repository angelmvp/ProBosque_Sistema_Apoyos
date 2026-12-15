"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { RanurasFotos } from "@/compartido/RanurasFotos";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Incidencia = { id: number; causa_texto: string; fecha_deteccion: string; descripcion: string; accion: string; accion_texto: string;
  estado: string; evidencias: number; motivo_levantamiento: string };
type Caso = { solicitud_id: number; folio: string; programa: string; nombre: string; estado: string; puede_registrar: boolean;
  verificacion: { cumple: boolean; porcentaje: string; minimo: string } | null;
  causas: { clave: string; texto: string }[];
  reintegro?: { monto: string; fecha_limite: string; dias: number; vencido: boolean; aviso: string } | null; acciones: { clave: string; texto: string }[]; incidencias: Incidencia[] };

const MAX_EVIDENCIAS = 3; // ranuras de HU-20 (pedido del equipo): de 1 a 3 archivos, fotos o PDF

// Mockup HU-25: causa, fecha en que se detectó y descripción; a la derecha «Acción derivada» con Cancelar y Registrar.
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const [c, setC] = useState<Caso | null>(null);
  const [errores, setErrores] = useState<Record<string, string>>({});
  const [mensaje, setMensaje] = useState("");
  const [motivos, setMotivos] = useState<Record<number, string>>({});
  const [evidencias, setEvidencias] = useState<File[]>([]);
  const cargar = () => api.obtener<Caso>(`/api/incidencias/solicitudes/${id}`).then(setC).catch((e) => setMensaje(e.message));
  useEffect(() => { void cargar(); }, [id]);
  async function registrar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const formulario = evento.currentTarget;
    const datos = new FormData(formulario);
    evidencias.forEach((a) => datos.append("evidencias", a));
    setErrores({}); setMensaje("");
    try { setC(await api.enviarFormulario<Caso>(`/api/incidencias/solicitudes/${id}`, datos)); formulario.reset(); setEvidencias([]); setMensaje("Incidencia registrada."); }
    catch (e) {
      if (e instanceof ErrorApi && e.campos.length) setErrores(Object.fromEntries(e.campos.map((x) => [x.campo, x.mensaje])));
      setMensaje((e as Error).message);
    }
  }
  async function levantar(incidencia: Incidencia) {
    try { setC(await api.enviarJson<Caso>(`/api/incidencias/${incidencia.id}/levantar`, { motivo: motivos[incidencia.id] ?? "" })); setMensaje("Suspensión levantada."); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!c) return <div className="sprint2-page"><Link href="/incumplimientos">← Incumplimientos</Link><p>{mensaje || "Cargando…"}</p></div>;
  const editable = tiene("incidencias.registrar") && c.puede_registrar;
  return <div className="sprint2-page">
    <Link href="/incumplimientos">← Incumplimientos</Link>
    <p className="eyebrow">HU-25 · Unidad Jurídica · Folio {c.folio}</p>
    <div className="encabezado-pagina"><h1>Registro de incumplimiento</h1>
      {c.verificacion && <span className={`s2-etiqueta ${c.verificacion.cumple ? "s2-exito" : "s2-error"}`}>Verificación: {c.verificacion.cumple ? "Cumple" : "No cumple"}</span>}</div>
    <p className="nota">{c.nombre} · {c.programa} · Estado: {c.estado.replace("_", " ")}</p>
    {c.reintegro && <p className="alerta" role="alert"><strong>Reintegro pendiente:</strong> {c.reintegro.monto && `$${c.reintegro.monto}`} a más tardar el {fechaCorta(c.reintegro.fecha_limite)} ({c.reintegro.dias} días naturales desde la baja){c.reintegro.vencido && " · plazo vencido"}.</p>}
    {mensaje && <p className={`s2-mensaje${Object.keys(errores).length ? " error" : ""}`} role="status">{mensaje}</p>}
    {editable ? <form onSubmit={registrar} noValidate><div className="s2-rejilla dos">
      <section className="tarjeta">
        <label className="s2-campo">Causa del incumplimiento
          <select name="causa" defaultValue="" aria-invalid={!!errores.causa}><option value="">Selecciona</option>
            {c.causas.map((x) => <option key={x.clave} value={x.clave}>{x.texto}</option>)}</select>
          {errores.causa && <span className="s2-error-campo">{errores.causa}</span>}</label>
        <label className="s2-campo">Fecha en que se detectó<input name="fecha_deteccion" type="date" aria-invalid={!!errores.fecha_deteccion} />
          {errores.fecha_deteccion && <span className="s2-error-campo">{errores.fecha_deteccion}</span>}</label>
        <label className="s2-campo">Descripción<textarea name="descripcion" rows={5} aria-invalid={!!errores.descripcion} />
          {errores.descripcion && <span className="s2-error-campo">{errores.descripcion}</span>}</label>
        <div className="s2-campo">Evidencia (obligatoria; de 1 a {MAX_EVIDENCIAS} fotos o PDF)
          <RanurasFotos maximo={MAX_EVIDENCIAS} rotulo="Evidencia" aceptar="application/pdf,image/png,image/jpeg"
            fotos={evidencias.map((f, i) => ({ clave: `${i}-${f.name}-${f.lastModified}`, nombre: f.name, archivo: f }))}
            alAgregar={(nuevas, sobrantes) => { setEvidencias([...evidencias, ...nuevas]);
              if (sobrantes) setMensaje(`Solo caben ${MAX_EVIDENCIAS} archivos; los demás no se tomaron.`); }}
            alQuitar={(i) => setEvidencias(evidencias.filter((_, j) => j !== i))} />
          {errores.evidencias && <span className="s2-error-campo">{errores.evidencias}</span>}</div>
      </section>
      <section className="tarjeta"><h2>Acción derivada</h2>
        <label className="s2-campo">Acción<select name="accion" defaultValue="suspension" aria-invalid={!!errores.accion}>
          {c.acciones.filter((a) => c.estado !== "suspendida" || a.clave === "baja").map((a) => <option key={a.clave} value={a.clave}>{a.texto}</option>)}</select>
          {errores.accion && <span className="s2-error-campo">{errores.accion}</span>}</label>
        <p className="nota">Las acciones posibles y sus plazos están por confirmar con jurídico. El pago queda detenido mientras exista un incumplimiento abierto.
          La baja cancela lo no pagado y libera el recurso para la sustitución. Si ya hubo pagos, la persona debe reintegrarlos en 10 días naturales.</p>
        <div className="acciones"><Link className="s2-boton secundario" href="/incumplimientos">Cancelar</Link>
          <button className="s2-boton primario" type="submit">Registrar incumplimiento</button></div>
      </section></div></form> :
      <p className="nota">{tiene("incidencias.registrar") ? "Esta solicitud ya no admite incidencias." : "Tu rol solo puede consultar las incidencias."}</p>}
    <section className="tarjeta"><h2>Historial</h2>
      {!c.incidencias.length ? <p className="s2-vacio">Sin incidencias registradas.</p> : <ul>{c.incidencias.map((i) =>
        <li key={i.id}><strong>{i.accion_texto}</strong> · {i.causa_texto} · detectada el {fechaCorta(i.fecha_deteccion)} · {i.evidencias} evidencia(s) · {i.estado}
          <br />{i.descripcion}{i.motivo_levantamiento && <><br />Levantada: {i.motivo_levantamiento}</>}
          {i.accion === "suspension" && i.estado === "vigente" && c.estado === "suspendida" && tiene("incidencias.registrar") && <div className="acciones">
            <input placeholder="Motivo para levantarla" value={motivos[i.id] ?? ""} onChange={(e) => setMotivos({ ...motivos, [i.id]: e.target.value })} />
            <button className="s2-boton secundario" type="button" onClick={() => void levantar(i)}>Levantar suspensión</button></div>}
        </li>)}</ul>}
    </section>
  </div>;
}
export default function PaginaIncumplimiento() { return <ProtegidaPorSesion permiso="incidencias.ver"><Contenido /></ProtegidaPorSesion>; }
