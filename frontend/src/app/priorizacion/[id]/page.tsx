"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { Propuesta, Puntajes } from "../tipos";

const MOTIVO: Record<string, string> = { cupo_agotado: "Cupos agotados", presupuesto_insuficiente: "El monto no cabe en el presupuesto restante; se siguió con la siguiente" };

/** HU-14 como el mockup HU14: solicitudes ordenadas a la izquierda y tarjeta de presupuesto a la derecha. */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const gestiona = tiene("priorizacion.gestionar");
  const [p, setP] = useState<Puntajes | null>(null);
  const [propuesta, setPropuesta] = useState<Propuesta | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [monto, setMonto] = useState("");
  const aplicar = (x: Propuesta | null) => { setPropuesta(x); setMonto(x?.monto_autorizado ?? ""); };
  const cargar = useCallback(async () => {
    try {
      setP(await api.obtener<Puntajes>(`/api/priorizacion/convocatorias/${id}/puntajes`));
      aplicar(await api.obtener<Propuesta>(`/api/priorizacion/convocatorias/${id}/propuesta`).catch(() => null));
    } catch (e) { setMensaje((e as Error).message); }
  }, [id]);
  useEffect(() => { void cargar(); }, [cargar]);
  async function recalcular() {
    try {
      aplicar(await api.enviarJson<Propuesta>(`/api/priorizacion/convocatorias/${id}/propuesta/corte`, { monto_autorizado: monto }, "PUT"));
      setMensaje("Monto guardado; se recalculó qué solicitudes caben en el corte.");
    } catch (e) { setMensaje((e as Error).message); }
  }
  async function accion(ruta: string, ok: string) {
    try { await api.accion(`/api/priorizacion/convocatorias/${id}/${ruta}`); setMensaje(ok); await cargar(); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!p) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const abierta = !propuesta || propuesta.estado === "propuesta";
  const editable = gestiona && !!propuesta?.monto_editable;
  const montoCambiado = editable && Number(monto) !== Number(propuesta?.monto_autorizado);
  const publicado = propuesta?.presupuesto_publicado ?? p.convocatoria.presupuesto_total;
  const sinPropuesta =[...p.puntajes].filter((s) => s.puntaje).sort((x, y) => y.puntaje!.total - x.puntaje!.total);
  const estadoTexto = propuesta ? (propuesta.estado === "propuesta" ? "Propuesta generada (se puede regenerar)"
    : propuesta.estado === "enviada_comite" ? "Enviada al comité" : "Cerrada por el comité") : "Sin propuesta";

  return <div className="sprint2-page">
    <Link href={`/priorizacion?convocatoria=${id}`}>← Puntaje y priorización</Link>
    <p className="eyebrow">HU-14 · Rol: Dirección de Restauración · {p.convocatoria.programa} · {p.convocatoria.titulo}</p>
    <h1>Lista de prelación y corte por presupuesto</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {!p.convocatoria.datos_completos && <p className="s2-mensaje error">La convocatoria no tiene presupuesto y tarifa: captúralos en la gestión de publicaciones para priorizar.</p>}

    <div className="s2-prelacion-columnas">
      <section className="tarjeta"><h2>Solicitudes ordenadas por puntaje</h2>
        <div className="s2-tabla-contenedor"><table className="s2-tabla">
          <thead><tr><th>Orden</th><th>Folio</th><th>Puntaje</th><th>Resultado</th></tr></thead>
          <tbody>{propuesta ? propuesta.items.map((i) => <tr key={i.solicitud_id}>
            <td>{i.posicion}</td><td>{i.folio}<br /><span className="nota">{i.nombre}</span></td><td>{i.puntaje}</td>
            <td>{i.resultado_propuesto === "asignada" ? <span className="s2-etiqueta s2-exito">Dentro del corte</span>
              : <span className="s2-etiqueta s2-aviso" title={MOTIVO[i.motivo] ?? ""}>Lista de espera #{i.orden_lista_espera}</span>}</td></tr>)
            : sinPropuesta.map((s, n) => <tr key={s.solicitud_id}>
              <td>{n + 1}</td><td>{s.folio}<br /><span className="nota">{s.nombre}</span></td><td>{s.puntaje!.total}</td>
              <td><span className="s2-etiqueta">Sin propuesta</span></td></tr>)}</tbody></table></div>
        <p className="s2-nota-mockup">Desempate por fecha de registro y luego por folio: por confirmar con el programa.</p>
        {propuesta && <details className="s2-desplegable"><summary>Ver monto y presupuesto restante de cada solicitud</summary>
          <div className="s2-tabla-contenedor"><table className="s2-tabla">
            <thead><tr><th>Folio</th><th>Monto</th><th>Presupuesto restante</th><th>Motivo</th></tr></thead>
            <tbody>{propuesta.items.map((i) => <tr key={i.solicitud_id}><td>{i.folio}</td><td>{dinero(i.monto)}</td>
              <td>{dinero(i.presupuesto_restante)}</td><td>{MOTIVO[i.motivo] ?? ""}</td></tr>)}</tbody></table></div>
        </details>}
      </section>

      <section className="tarjeta"><h2>Presupuesto</h2>
        <label className="s2-campo">Presupuesto disponible ($)
          {editable ? <input type="number" min="0" step="0.01" value={monto} onChange={(e) => setMonto(e.target.value)} />
            : <input readOnly value={dinero(propuesta?.monto_autorizado ?? publicado)} />}</label>
        {editable && <button type="button" className="s2-boton secundario" disabled={!montoCambiado || monto === ""}
          onClick={recalcular}>Recalcular corte</button>}
        <p className="s2-nota">{editable ? `Publicado en la convocatoria: ${dinero(publicado)}. Puedes cambiarlo mientras no envíes la propuesta.`
          : "Viene de la convocatoria (gestión de publicaciones)."}</p>
        <div className="s2-superficie"><span>Monto acumulado</span><strong>{propuesta ? dinero(propuesta.total_asignado) : "—"}</strong></div>
        <div className="s2-superficie"><span>Solicitudes dentro del corte</span>
          <strong>{propuesta ? `${propuesta.asignadas} de ${propuesta.items.length} (según presupuesto)` : "—"}</strong></div>
        <div className="s2-superficie"><span>Estado</span><strong>{estadoTexto}</strong></div>
        {gestiona && abierta && <div className="acciones s2-acciones-cierre">
          <button className="s2-boton secundario" disabled={!p.convocatoria.datos_completos || !sinPropuesta.length}
            onClick={() => accion("propuesta", propuesta ? "Propuesta regenerada." : "Propuesta generada.")}>{propuesta ? "Regenerar propuesta" : "Generar propuesta"}</button>
          <button className="s2-boton primario" disabled={!propuesta || montoCambiado}
            title={montoCambiado ? "Recalcula el corte antes de enviar" : ""} onClick={() => {
            if (window.confirm("Al enviar al comité el puntaje se congela y la propuesta ya no se regenera. ¿Enviar?")) void accion("propuesta/enviar", "Propuesta enviada al comité."); }}>Enviar a aprobación</button>
        </div>}
      </section>
    </div>
  </div>;
}
export default function PaginaPriorizacionConvocatoria() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
