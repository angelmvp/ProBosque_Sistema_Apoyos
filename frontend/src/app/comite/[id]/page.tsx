"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Acuerdo = { solicitud_id: number; posicion: number; folio: string; nombre: string; puntaje: number; monto: string; tecnico_procede: boolean;
  propuesta: { resultado: string; motivo: string; orden_lista_espera: number | null };
  decision: string; motivo: string; modifica_propuesta: boolean; orden_lista_espera: number | null; juridico_procedente: boolean };
type Integrante = { id: number; nombre: string; cargo: string; presente: boolean; voto: string | null };
type Detalle = {
  convocatoria: { programa: string; titulo: string };
  priorizacion: { estado: string; presupuesto_total: string; cupos_maximos: number };
  acta: { estado: string; numero_acuerdo: string; fecha_sesion: string | null; quorum_requerido: number };
  integrantes: Integrante[]; acuerdos: Acuerdo[]; nota: string;
  listados: { aprobados: { folio: string; nombre: string }[]; lista_espera: { folio: string; nombre: string }[]; no_procedentes: { folio: string; nombre: string; motivo: string }[] };
  resumen: { aprobadas: number; monto_aprobado: string; presentes: number; a_favor: number; en_contra: number; abstencion: number };
};
const DECISION: Record<string, string> = { aprobada: "Aprobada", lista_espera: "Lista de espera", no_aprobada: "No aprobada" };
const PROPUESTA: Record<string, string> = { asignada: "Asignada", lista_espera: "Lista de espera" };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<Detalle | null>(null);
  const [acuerdos, setAcuerdos] = useState<Acuerdo[]>([]);
  const [integrantes, setIntegrantes] = useState<Integrante[]>([]);
  const [fecha, setFecha] = useState("");
  const [mensaje, setMensaje] = useState("");
  const [campos, setCampos] = useState<{ campo: string; mensaje: string }[]>([]);
  const aplicar = (x: Detalle) => { setD(x); setAcuerdos(x.acuerdos); setIntegrantes(x.integrantes); setFecha(x.acta.fecha_sesion ?? ""); };
  useEffect(() => { api.obtener<Detalle>(`/api/comite/convocatorias/${id}`).then(aplicar).catch((e) => setMensaje(e.message)); }, [id]);
  async function llamar(ruta: string, metodo: string, cuerpo: unknown, ok: string) {
    setCampos([]);
    try { aplicar(await api.enviarJson<Detalle>(`/api/comite/convocatorias/${id}/${ruta}`, cuerpo, metodo)); setMensaje(ok); }
    catch (e) { setMensaje((e as Error).message); if (e instanceof ErrorApi) setCampos(e.campos); }
  }
  if (!d) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const emitida = d.acta.estado === "emitida";
  const cambiar = (i: number, parte: Partial<Acuerdo>) => setAcuerdos(acuerdos.map((a, n) => (n === i ? { ...a, ...parte } : a)));
  const cambiarVoto = (i: number, parte: Partial<Integrante>) => setIntegrantes(integrantes.map((x, n) => (n === i ? { ...x, ...parte } : x)));
  const r = d.resumen;
  return <div className="sprint2-page">
    <Link href="/comite">← Comité</Link>
    <p className="eyebrow">HU-15 · Rol: Secretaría Técnica (Dirección General)</p>
    <h1>{d.convocatoria.programa}</h1>
    <p className="nota">{d.convocatoria.titulo} · Presupuesto {dinero(d.priorizacion.presupuesto_total)} · {d.priorizacion.cupos_maximos} cupos</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {campos.length > 0 && <div className="s2-mensaje error"><ul>{campos.map((c, n) => <li key={n}>{c.mensaje}</li>)}</ul></div>}

    <section className="tarjeta"><h2>Acuerdos por solicitud</h2>
      <label>Fecha de la sesión<input type="date" disabled={emitida} value={fecha} onChange={(e) => setFecha(e.target.value)} /></label>
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio / solicitante</th><th>Técnico</th><th>Jurídico</th><th>Puntaje</th><th>Monto</th><th>Propuesta</th><th>Decisión</th><th>Motivo (obligatorio al rechazar o cambiar lo propuesto)</th></tr></thead>
        <tbody>{acuerdos.map((a, i) => <tr key={a.solicitud_id}>
          <td>{a.folio}<br /><span className="nota">{a.nombre}</span></td>
          <td>{a.tecnico_procede ? <span className="s2-etiqueta s2-exito">Procede</span> : <span className="s2-etiqueta s2-aviso">Pendiente</span>}</td>
          <td>{a.juridico_procedente ? <span className="s2-etiqueta s2-exito">Procede</span> : <span className="s2-etiqueta s2-aviso">Pendiente</span>}
            {!a.juridico_procedente && <><br /><span className="nota">Disponible al emitirse ambos dictámenes; no se puede aprobar</span></>}</td>
          <td>{a.puntaje}</td><td>{dinero(a.monto)}</td>
          <td>{PROPUESTA[a.propuesta.resultado]}{a.propuesta.orden_lista_espera ? ` #${a.propuesta.orden_lista_espera}` : ""}</td>
          <td>{emitida ? <>{DECISION[a.decision]}{a.orden_lista_espera ? ` #${a.orden_lista_espera}` : ""}</> :
            <select value={a.decision} onChange={(e) => cambiar(i, { decision: e.target.value })}>
              {Object.entries(DECISION).map(([v, t]) => <option key={v} value={v}>{t}</option>)}</select>}</td>
          <td>{emitida ? a.motivo : <input value={a.motivo} placeholder="Obligatorio si cambia lo propuesto" onChange={(e) => cambiar(i, { motivo: e.target.value })} />}</td>
        </tr>)}</tbody></table></div>
      {!emitida && <div className="acciones"><button className="s2-boton secundario" onClick={() => llamar("acuerdos", "PUT", {
        fecha_sesion: fecha || null, acuerdos: acuerdos.map((a) => ({ solicitud_id: a.solicitud_id, decision: a.decision, motivo: a.motivo })) }, "Acuerdos guardados.")}>Guardar acuerdos</button></div>}
    </section>

    <section className="tarjeta"><h2>Asistencia y votos</h2>
      <p className="nota">{d.nota}</p>
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Integrante</th><th>Cargo</th><th>Presente</th><th>Voto</th></tr></thead>
        <tbody>{integrantes.map((x, i) => <tr key={x.id}><td>{x.nombre}</td><td>{x.cargo}</td>
          <td><input type="checkbox" disabled={emitida} checked={x.presente} onChange={(e) => cambiarVoto(i, { presente: e.target.checked, voto: e.target.checked ? x.voto : null })} /></td>
          <td><select disabled={emitida || !x.presente} value={x.voto ?? ""} onChange={(e) => cambiarVoto(i, { voto: e.target.value || null })}>
            <option value="">—</option><option value="a_favor">A favor</option><option value="en_contra">En contra</option><option value="abstencion">Abstención</option></select></td></tr>)}</tbody></table></div>
      <p className="nota">Quórum requerido: {d.acta.quorum_requerido} presentes · Presentes {r.presentes} · A favor {r.a_favor} · En contra {r.en_contra} · Abstenciones {r.abstencion}</p>
      {!emitida && <div className="acciones"><button className="s2-boton secundario" onClick={() => llamar("votos", "PUT", {
        votos: integrantes.map((x) => ({ integrante_id: x.id, presente: x.presente, voto: x.presente ? x.voto : null })) }, "Votos guardados.")}>Guardar votos</button></div>}
    </section>

    <section className="tarjeta"><h2>Acuerdos y listados del comité</h2>
      <p className="nota">Al emitir el acta quedan autorizados los listados para su publicación (HU-16).</p>
      <div className="s2-resumen">
        <div><strong>Aprobados ({d.listados.aprobados.length})</strong>{d.listados.aprobados.map((x) => <div key={x.folio}>{x.folio} · {x.nombre}</div>)}</div>
        <div><strong>En lista de espera ({d.listados.lista_espera.length})</strong>{d.listados.lista_espera.map((x) => <div key={x.folio}>{x.folio} · {x.nombre}</div>)}</div>
        <div><strong>No procedentes ({d.listados.no_procedentes.length})</strong>{d.listados.no_procedentes.map((x) => <div key={x.folio}>{x.folio} · {x.nombre} · {x.motivo}</div>)}</div>
      </div>
    </section>
    {!emitida && <div className="acciones"><button className="s2-boton primario" onClick={() => {
      if (window.confirm("El acta emitida no se puede modificar, cambia el estado de las solicitudes y autoriza la publicación de listados. ¿Emitir?")) void llamar("acta/emitir", "POST", undefined, "Acta emitida."); }}>Emitir acta y autorizar publicación de listados</button></div>}
    {emitida && <section className="tarjeta"><h2>Acta {d.acta.numero_acuerdo}</h2>
      <p className="nota">Aprobadas: {r.aprobadas} · Monto aprobado {dinero(r.monto_aprobado)}. El acta es inmutable.</p>
      <VisorPdf ruta={`/api/comite/convocatorias/${id}/acta/archivo`} titulo="Acta del comité" nombreDescarga={`${d.acta.numero_acuerdo}.pdf`} alto="50vh" />
    </section>}
  </div>;
}
export default function PaginaComiteConvocatoria() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
