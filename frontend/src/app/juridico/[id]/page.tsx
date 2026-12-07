"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Marcas = {
  resultado: string; motivo: string; observaciones: string; estado: string; emitido_en: string | null;
  en_listado_incumplidos: boolean; tiene_adeudo: boolean; litigio_predio: boolean; documentos_sin_validez: boolean;
  sancion_profepa: boolean;
};
type Detalle = {
  folio: string | null; programa: string; municipio: string; estado_solicitud: string;
  contexto: { dictamen_tecnico_previo: string; marcas_de_oficio: Record<string, boolean>; aviso_profepa: string; impedimentos: Record<string, string>;
    coincidencias: { nombre: string; tipo: string; motivo: string; identificador: string }[] };
  dictamen: Marcas;
};

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const puedeDictaminar = tiene("juridico.dictaminar");
  const [d, setD] = useState<Detalle | null>(null);
  const [f, setF] = useState<Marcas | null>(null);
  const [mensaje, setMensaje] = useState("");
  const aplicar = (x: Detalle) => { setD(x); setF(x.dictamen); };
  useEffect(() => { api.obtener<Detalle>(`/api/juridico/solicitudes/${id}`).then(aplicar).catch((e) => setMensaje(e.message)); }, [id]);
  async function llamar(ruta: "" | "/emitir", metodo: string, ok: string) {
    try { aplicar(await api.enviarJson<Detalle>(`/api/juridico/solicitudes/${id}${ruta}`, f, metodo)); setMensaje(ok); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!d || !f) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const emitido = f.estado === "emitido";
  const bloqueado = emitido || !puedeDictaminar;
  const hayImpedimento = Object.keys(d.contexto.impedimentos).some((c) => f[c as keyof Marcas]);
  const etiqueta = (r: string) => (r === "procedente" ? "Procedente" : "No procedente");
  return <div className="sprint2-page">
    <Link href="/juridico">← Dictamen jurídico</Link>
    <p className="eyebrow">HU-12 · Rol: Unidad Jurídica</p>
    <h1>Dictamen jurídico · Folio {d.folio}</h1>
    <p className="nota">{d.programa} · {d.municipio}</p>
    <p>Dictamen técnico previo: <span className="s2-etiqueta s2-exito">{d.contexto.dictamen_tecnico_previo === "procede" ? "Procede" : "Sin dictamen"}</span></p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {d.contexto.coincidencias.length > 0 && <div className="s2-mensaje error"><strong>Coincidencias en el catálogo de incumplidos (datos ficticios)</strong>
      <ul>{d.contexto.coincidencias.map((c) => <li key={c.identificador}>{c.nombre} · {c.tipo}: {c.motivo}</li>)}</ul></div>}
    <section className="tarjeta"><h2>Revisión de acreditación legal: impedimentos (por confirmar)</h2>
      <p className="nota">Con cualquiera marcado la solicitud es no procedente y el motivo es obligatorio. Las dos primeras marcas se precargan del catálogo; si las corriges, explícalo en observaciones.</p>
      {Object.entries(d.contexto.impedimentos).map(([c, t]) => (
        <label key={c} className="s2-check"><input type="checkbox" disabled={bloqueado} checked={!!f[c as keyof Marcas]}
          onChange={(e) => setF({ ...f, [c]: e.target.checked })} /> {t}</label>))}
    </section>
    <section className="tarjeta"><h2>Sanción PROFEPA</h2>
      <label className="s2-check"><input type="checkbox" disabled={bloqueado} checked={f.sancion_profepa}
        onChange={(e) => setF({ ...f, sancion_profepa: e.target.checked })} /> La persona tiene una sanción de PROFEPA</label>
      <p className="nota">{d.contexto.aviso_profepa}</p>
    </section>
    <form className="formulario" onSubmit={(e) => e.preventDefault()}>
      <label>Resultado
        <select disabled={bloqueado || hayImpedimento} value={hayImpedimento ? "no_procedente" : f.resultado}
          onChange={(e) => setF({ ...f, resultado: e.target.value })}>
          <option value="">Selecciona</option><option value="procedente">Procedente</option><option value="no_procedente">No procedente</option></select></label>
      <label>Fundamento (motivo del resultado)<textarea disabled={bloqueado} rows={4} value={f.motivo} onChange={(e) => setF({ ...f, motivo: e.target.value })} /></label>
      <label>Observaciones<textarea disabled={bloqueado} rows={3} value={f.observaciones} onChange={(e) => setF({ ...f, observaciones: e.target.value })} /></label>
    </form>
    {!bloqueado && <div className="acciones">
      <button className="s2-boton secundario" onClick={() => llamar("", "PUT", "Borrador guardado.")}>Guardar borrador</button>
      <button className="s2-boton primario" onClick={() => llamar("/emitir", "POST", "Dictamen jurídico emitido.")}>Emitir dictamen</button></div>}
    {emitido && <>
      <p className="nota">Emitido el {new Date(f.emitido_en!).toLocaleString("es-MX")} · Resultado: <strong>{etiqueta(f.resultado)}</strong> · La solicitud quedó {d.estado_solicitud === "factible" ? "factible" : "no procedente"}.</p>
      <VisorPdf ruta={`/api/juridico/solicitudes/${id}/archivo`} titulo="Dictamen jurídico" nombreDescarga={`dictamen-juridico-${d.folio}.pdf`} alto="50vh" />
    </>}
  </div>;
}
export default function PaginaDictamenJuridico() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
