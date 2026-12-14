"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { Acuerdo, DECISION, Detalle, Integrante, PROPUESTA } from "../tipos";

/** HU-15 como el mockup HU15: tabla con Aprobar / Rechazar por solicitud y un solo cuadro de motivo.
 *  A la derecha, «Ver solicitud» y «Ver expediente» en solo lectura (pedido del equipo, 2026-12-10).
 *  La lista de espera (D9), la fecha de la sesión y los votos (D8) se conservan porque el acta los exige. */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [d, setD] = useState<Detalle | null>(null);
  const [acuerdos, setAcuerdos] = useState<Acuerdo[]>([]);
  const [integrantes, setIntegrantes] = useState<Integrante[]>([]);
  const [fecha, setFecha] = useState("");
  const [elegida, setElegida] = useState(0);
  const [mensaje, setMensaje] = useState("");
  const [monto, setMonto] = useState("");
  const [campos, setCampos] = useState<{ campo: string; mensaje: string }[]>([]);
  const aplicar = (x: Detalle) => { setD(x); setAcuerdos(x.acuerdos); setIntegrantes(x.integrantes); setFecha(x.acta.fecha_sesion ?? ""); setMonto(x.priorizacion.monto_autorizado ?? ""); };
  useEffect(() => { api.obtener<Detalle>(`/api/comite/convocatorias/${id}`).then(aplicar).catch((e) => setMensaje(e.message)); }, [id]);

  async function guardar(): Promise<boolean> {
    setCampos([]);
    try {
      await api.enviarJson<Detalle>(`/api/comite/convocatorias/${id}/acuerdos`, {
        fecha_sesion: fecha || null, acuerdos: acuerdos.map((a) => ({ solicitud_id: a.solicitud_id, decision: a.decision, motivo: a.decision === "aprobada" ? "" : a.motivo })) }, "PUT");
      aplicar(await api.enviarJson<Detalle>(`/api/comite/convocatorias/${id}/votos`, {
        votos: integrantes.map((x) => ({ integrante_id: x.id, presente: x.presente, voto: x.presente ? x.voto : null })) }, "PUT"));
      setMensaje("Decisiones, sesión y votos guardados.");
      return true;
    } catch (e) {
      setMensaje((e as Error).message); if (e instanceof ErrorApi) setCampos(e.campos);
      return false;
    }
  }

  async function recalcular() {
    setCampos([]);
    try {
      aplicar(await api.enviarJson<Detalle>(`/api/comite/convocatorias/${id}/corte`, { monto_autorizado: monto }, "PUT"));
      setMensaje("Monto autorizado guardado; se recalculó qué solicitudes caben en el corte.");
    } catch (e) { setMensaje((e as Error).message); if (e instanceof ErrorApi) setCampos(e.campos); }
  }

  if (!d) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const emitida = d.acta.estado === "emitida";
  const hoy = new Date().toLocaleDateString("en-CA"); // la sesión es hoy o después, no en el pasado
  const cambiar = (i: number, parte: Partial<Acuerdo>) => { setElegida(i); setAcuerdos(acuerdos.map((a, n) => (n === i ? { ...a, ...parte } : a))); };
  const cambiarVoto = (i: number, parte: Partial<Integrante>) => setIntegrantes(integrantes.map((x, n) => (n === i ? { ...x, ...parte } : x)));
  // Contexto de presupuesto: lo que traía la propuesta y lo que suman las aprobadas que se van marcando.
  const sumar = (lista: Acuerdo[]) => lista.reduce((total, a) => total + Number(a.monto), 0);
  const propuestas = acuerdos.filter((a) => a.propuesta.resultado === "asignada");
  const marcadas = acuerdos.filter((a) => a.decision === "aprobada");
  const diferencia = Number(d.priorizacion.monto_autorizado) - sumar(marcadas);
  // Un cuadro de motivo por cada solicitud que lo exige (o que ya lo tiene), más el del renglón elegido.
  const exigeMotivo = (a: Acuerdo) => a.juridico_procedente && a.decision !== "aprobada" && a.decision !== (a.propuesta.resultado === "asignada" ? "aprobada" : "lista_espera");
  const conMotivo = acuerdos.map((a, i) => ({ a, i })).filter(({ a, i }) => a.decision !== "aprobada" && (exigeMotivo(a) || a.motivo || (!emitida && i === elegida)));
  const r = d.resumen;
  const boton = (i: number, a: Acuerdo, valor: string, texto: string, clase: string) =>
    <button type="button" className={`s2-boton ${clase}${a.decision === valor ? " activo" : ""}`} aria-pressed={a.decision === valor}
      onClick={() => cambiar(i, { decision: valor })}>{texto}</button>;

  return <div className="sprint2-page s2-comite-ancha">
    <Link href="/comite">← Comité</Link>
    <p className="eyebrow">HU-15 · Rol: Dirección General (Secretaría Técnica del comité) · {d.convocatoria.programa} · {d.convocatoria.titulo}</p>
    <h1>Aprobación de solicitudes</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {campos.length > 0 && <div className="s2-mensaje error"><ul>{campos.map((c, n) => <li key={n}>{c.mensaje}</li>)}</ul></div>}

    <section className="tarjeta">
      <p className="s2-nota">Presupuesto estimado publicado: <strong>{Number(d.priorizacion.presupuesto_publicado).toLocaleString("es-MX", { style: "currency", currency: "MXN" })}</strong></p>
      <label className="s2-campo">Monto autorizado para el corte ($)
        <input type="number" min="0" step="0.01" value={monto} disabled={emitida || !d.priorizacion.editable}
          onChange={(e) => setMonto(e.target.value)} /></label>
      {!emitida && d.priorizacion.editable && <button type="button" className="s2-boton secundario" onClick={recalcular}>Recalcular corte</button>}
      <p className="s2-nota">El corte se define solo por presupuesto; el monto puede superar el publicado y queda registrado en el acta.</p>
      <div className="s2-superficie"><span>La propuesta que llegó al comité asigna</span><strong>{dinero(String(sumar(propuestas)))} ({propuestas.length} solicitudes)</strong></div>
      <div className="s2-superficie"><span>Marcadas como aprobadas</span><strong>{dinero(String(sumar(marcadas)))} ({marcadas.length} solicitudes)</strong></div>
      <div className="s2-superficie"><span>{diferencia < 0 ? "Excede el monto autorizado por" : "Restante del monto autorizado"}</span><strong>{dinero(String(Math.abs(diferencia)))}</strong></div>
      {!emitida && diferencia < 0 && <p className="s2-mensaje error" role="alert">Las aprobadas superan el monto autorizado: el acta no se podrá emitir. Pasa alguna a lista de espera o cambia el monto.</p>}
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio / solicitante</th><th>Técnico</th><th>Jurídico</th><th>Puntaje</th><th>Decisión</th><th>Consultar</th></tr></thead>
        <tbody>{acuerdos.map((a, i) => <tr key={a.solicitud_id} className={i === elegida ? "s2-fila-elegida" : ""} onClick={() => setElegida(i)}>
          <td>{a.folio} · {a.nombre}</td>
          <td>{a.tecnico_procede ? <span className="s2-etiqueta s2-exito">Procede</span> : <span className="s2-etiqueta s2-aviso">Pendiente</span>}</td>
          <td>{a.juridico_procedente ? <span className="s2-etiqueta s2-exito">Procede</span> : <span className="s2-etiqueta s2-aviso">Pendiente</span>}</td>
          <td>{a.puntaje}</td>
          <td>{!a.juridico_procedente ? <span className="nota">Disponible al emitirse ambos dictámenes</span>
            : emitida ? <>{DECISION[a.decision]}{a.orden_lista_espera ? ` #${a.orden_lista_espera}` : ""}</>
            : <div className="acciones s2-decision">
                {boton(i, a, "aprobada", "Aprobar", "primario")}
                {boton(i, a, "lista_espera", "Lista de espera", "secundario")}
                {boton(i, a, "no_aprobada", "Rechazar", "rechazar")}
              </div>}
            <span className="nota">Propuesta: {PROPUESTA[a.propuesta.resultado]}{a.propuesta.orden_lista_espera ? ` #${a.propuesta.orden_lista_espera}` : ""} · {dinero(a.monto)}</span></td>
          <td><div className="acciones s2-decision">
            <Link className="s2-boton secundario" href={`/recepcion/${a.solicitud_id}?lectura=1&volver=/comite/${id}`}>Ver solicitud</Link>
            {a.expediente_id && <Link className="s2-boton secundario" href={`/expedientes/${a.expediente_id}?volver=/comite/${id}`}>Ver expediente</Link>}
          </div></td>
        </tr>)}</tbody></table></div>
    </section>

    {conMotivo.length > 0 && <section className="tarjeta s2-motivo-comite">
      {conMotivo.map(({ a, i }) => <label key={a.solicitud_id} className="s2-campo">
        Motivo de {a.folio} ({exigeMotivo(a) ? `obligatorio: ${DECISION[a.decision].toLowerCase()}` : "opcional"})
        <textarea rows={3} disabled={emitida} value={a.motivo} onFocus={() => setElegida(i)} onChange={(e) => cambiar(i, { motivo: e.target.value })} /></label>)}
      {!emitida && <p className="s2-nota">Las aprobadas no llevan motivo. Es obligatorio al rechazar o al pasar a lista de espera algo propuesto como asignado.</p>}
    </section>}

    <details className="s2-desplegable s2-dictamen-seccion" open={!emitida}>
      <summary>Sesión del comité: fecha, asistencia y votos (necesarios para emitir el acta)</summary>
      <label className="s2-campo s2-fecha-sesion">Fecha de la sesión<input type="date" min={hoy} disabled={emitida} value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
      <p className="nota">{d.nota}</p>
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Integrante</th><th>Cargo</th><th>Presente</th><th>Voto</th></tr></thead>
        <tbody>{integrantes.map((x, i) => <tr key={x.id}><td>{x.nombre}</td><td>{x.cargo}</td>
          <td><input type="checkbox" disabled={emitida} checked={x.presente} onChange={(e) => cambiarVoto(i, { presente: e.target.checked, voto: e.target.checked ? x.voto : null })} /></td>
          <td><select disabled={emitida || !x.presente} value={x.voto ?? ""} onChange={(e) => cambiarVoto(i, { voto: e.target.value || null })}>
            <option value="">—</option><option value="a_favor">A favor</option><option value="en_contra">En contra</option><option value="abstencion">Abstención</option></select></td></tr>)}</tbody></table></div>
      <p className="nota">Quórum requerido: {d.acta.quorum_requerido} presentes · Presentes {r.presentes} · A favor {r.a_favor} · En contra {r.en_contra} · Abstenciones {r.abstencion}</p>
    </details>

    <div className="acciones s2-acciones-derecha">
      {!emitida && <button className="s2-boton secundario" onClick={() => void guardar()}>Guardar</button>}
      <button className="s2-boton primario" onClick={async () => { if (emitida || await guardar()) router.push(`/comite/${id}/acuerdos`); }}>
        {emitida ? "Ver acuerdos y listados →" : "Guardar y ver acuerdos y listados →"}</button>
    </div>
  </div>;
}
export default function PaginaComiteConvocatoria() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
