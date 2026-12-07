"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Criterio = { clave: string; criterio: string; puntos: number; maximo: number; origen: string; dato: string };
type Puntajes = {
  convocatoria: { programa: string; titulo: string; presupuesto_total: string | null; cupos_maximos: number | null;
    tarifa_por_ha: string | null; datos_completos: boolean; propuesta: string | null };
  puntajes: { solicitud_id: number; folio: string; nombre: string; puntaje: { total: number; maximo: number; congelado: boolean; detalle: Criterio[] } | null }[];
  nota: string;
};
type Propuesta = {
  estado: string; presupuesto_total: string; cupos_maximos: number; total_asignado: string; cupos_usados: number; nota: string;
  items: { solicitud_id: number; posicion: number; folio: string; nombre: string; puntaje: number; monto: string;
    resultado_propuesto: string; motivo: string; orden_lista_espera: number | null; presupuesto_restante: string }[];
};
const MOTIVO: Record<string, string> = { cupo_agotado: "Cupos agotados", presupuesto_insuficiente: "El monto no cabe en el presupuesto restante; se siguió con la siguiente" };

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const gestiona = tiene("priorizacion.gestionar");
  const [p, setP] = useState<Puntajes | null>(null);
  const [propuesta, setPropuesta] = useState<Propuesta | null>(null);
  const [mensaje, setMensaje] = useState("");
  const cargar = useCallback(async () => {
    try {
      setP(await api.obtener<Puntajes>(`/api/priorizacion/convocatorias/${id}/puntajes`));
      setPropuesta(await api.obtener<Propuesta>(`/api/priorizacion/convocatorias/${id}/propuesta`).catch(() => null));
    } catch (e) { setMensaje((e as Error).message); }
  }, [id]);
  useEffect(() => { void cargar(); }, [cargar]);
  async function accion(ruta: string, ok: string) {
    try { await api.accion(`/api/priorizacion/convocatorias/${id}/${ruta}`); setMensaje(ok); await cargar(); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!p) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const abierta = !propuesta || propuesta.estado === "propuesta";
  const enPropuesta = (solicitudId: number) => propuesta?.items.find((i) => i.solicitud_id === solicitudId);
  const ranking = [...p.puntajes].filter((s) => s.puntaje).sort((x, y) => (y.puntaje!.total - x.puntaje!.total)).map((s) => s.solicitud_id);
  const orden = (solicitudId: number) => enPropuesta(solicitudId)?.posicion ?? (ranking.indexOf(solicitudId) + 1 || "—");
  const estadoPuntaje = (solicitudId: number) => {
    const i = enPropuesta(solicitudId);
    if (!i) return <span className="s2-etiqueta">Sin priorizar</span>;
    return i.resultado_propuesto === "asignada" ? <span className="s2-etiqueta s2-exito">Priorizada</span> : <span className="s2-etiqueta s2-aviso">En espera</span>;
  };
  return <div className="sprint2-page">
    <Link href="/priorizacion">← Priorización</Link>
    <p className="eyebrow">HU-13 y HU-14 · Rol: Dirección</p>
    <h1>{p.convocatoria.programa}</h1>
    <p className="nota">{p.convocatoria.titulo} · Presupuesto {dinero(p.convocatoria.presupuesto_total)} · {p.convocatoria.cupos_maximos ?? "—"} cupos · Tarifa {dinero(p.convocatoria.tarifa_por_ha)}/ha</p>
    <p className="s2-mensaje"><strong>Valores de referencia.</strong> {p.nota}</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}

    <section className="tarjeta"><h2>Puntaje y priorización de solicitudes</h2>
      {!p.puntajes.length ? <p className="s2-vacio">No hay solicitudes factibles.</p> :
        <div className="s2-tabla-contenedor"><table className="s2-tabla">
          <thead><tr><th>Orden</th><th>Folio / solicitante</th><th>Puntaje total</th><th>Estado</th><th>Desglose por criterio</th></tr></thead>
          <tbody>{p.puntajes.map((s) => <tr key={s.solicitud_id}>
            <td>{orden(s.solicitud_id)}</td><td>{s.folio}<br /><span className="nota">{s.nombre}</span></td>
            <td>{s.puntaje ? `${s.puntaje.total} / ${s.puntaje.maximo}` : "Sin calcular"}{s.puntaje?.congelado && " 🔒"}</td>
            <td>{estadoPuntaje(s.solicitud_id)}</td>
            <td>{s.puntaje && <details><summary>Ver criterios</summary>
              <table className="s2-tabla"><thead><tr><th>Criterio</th><th>Dato</th><th>Origen</th><th>Pts</th></tr></thead>
                <tbody>{s.puntaje.detalle.map((c) => <tr key={c.clave}><td>{c.criterio}</td><td>{c.dato}</td><td>{c.origen}</td><td>{c.puntos} / {c.maximo}</td></tr>)}</tbody></table>
            </details>}</td></tr>)}</tbody></table></div>}
      {gestiona && abierta && <div className="acciones"><button className="s2-boton secundario" onClick={() => accion("puntajes", "Puntajes calculados.")}>{p.puntajes.some((s) => s.puntaje) ? "Recalcular prioridad" : "Calcular prioridad"}</button></div>}
    </section>

    <section className="tarjeta"><h2>Lista de prelación y corte por presupuesto</h2>
      <p className="nota">Orden por puntaje; desempate por fecha de registro y luego folio (por confirmar con el programa).</p>
      {!p.convocatoria.datos_completos && <p className="s2-mensaje error">La convocatoria no tiene presupuesto, cupos y tarifa: captúralos en la gestión de publicaciones para priorizar.</p>}
      {propuesta ? <>
        <p className="nota">Estado: <strong>{propuesta.estado === "propuesta" ? "propuesta (se puede regenerar)" : propuesta.estado === "enviada_comite" ? "enviada al comité" : "cerrada por el comité"}</strong> · Asignado {dinero(propuesta.total_asignado)} de {dinero(propuesta.presupuesto_total)} · {propuesta.cupos_usados} de {propuesta.cupos_maximos} cupos</p>
        <div className="s2-tabla-contenedor"><table className="s2-tabla">
          <thead><tr><th>Orden</th><th>Folio</th><th>Solicitante</th><th>Puntaje</th><th>Monto</th><th>Resultado</th><th>Motivo</th><th>Presupuesto restante</th></tr></thead>
          <tbody>{propuesta.items.map((i) => <tr key={i.solicitud_id}>
            <td>{i.posicion}</td><td>{i.folio}</td><td>{i.nombre}</td><td>{i.puntaje}</td><td>{dinero(i.monto)}</td>
            <td>{i.resultado_propuesto === "asignada" ? <span className="s2-etiqueta s2-exito">Dentro del corte</span> : <span className="s2-etiqueta s2-aviso">Lista de espera #{i.orden_lista_espera}</span>}</td>
            <td>{MOTIVO[i.motivo] ?? ""}</td><td>{dinero(i.presupuesto_restante)}</td></tr>)}</tbody></table></div>
        <div className="s2-resumen"><div><span className="nota">Presupuesto disponible</span><br /><strong>{dinero(propuesta.presupuesto_total)}</strong></div>
          <div><span className="nota">Monto acumulado</span><br /><strong>{dinero(propuesta.total_asignado)}</strong></div>
          <div><span className="nota">Solicitudes dentro del corte</span><br /><strong>{propuesta.cupos_usados} de {propuesta.cupos_maximos} cupos</strong></div></div>
      </> : <p className="s2-vacio">Todavía no se genera la propuesta.</p>}
      {gestiona && abierta && <div className="acciones">
        <button className="s2-boton secundario" disabled={!p.convocatoria.datos_completos || !p.puntajes.length}
          onClick={() => accion("propuesta", propuesta ? "Propuesta regenerada." : "Propuesta generada.")}>{propuesta ? "Regenerar propuesta" : "Generar propuesta"}</button>
        {propuesta && <button className="s2-boton primario" onClick={() => { if (window.confirm("Al enviar al comité el puntaje se congela y la propuesta ya no se regenera. ¿Enviar?")) void accion("propuesta/enviar", "Propuesta enviada al comité."); }}>Enviar a aprobación</button>}
      </div>}
    </section>
  </div>;
}
export default function PaginaPriorizacionConvocatoria() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
