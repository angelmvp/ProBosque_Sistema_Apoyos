"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Detalle = {
  folio: string | null; programa: string; municipio: string;
  contexto: { expediente_completo: boolean; pendientes: string[]; automaticos: Record<string, boolean>; etiquetas: Record<string, string>;
    poligono: { superficie_calculada_ha: number; superficie_declarada_ha: number | null; elegible: boolean; motivo: string } | null };
  dictamen: { estado: string; resultado: string; fundamento: string; observaciones: string; restriccion: string; emitido_en: string | null;
    criterios: Record<string, boolean | string> } | null;
};

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<Detalle | null>(null);
  const [crit, setCrit] = useState({ zona_elegible: false, vegetacion_acorde: false, recibe_otro_pago_ambiental: false,
    zona_prioritaria: false, sin_sobreposicion: false, primera_vez: false, observaciones_viabilidad: "" });
  const [resultado, setResultado] = useState("");
  const [fundamento, setFundamento] = useState("");
  const [observaciones, setObservaciones] = useState("");
  const [mensaje, setMensaje] = useState("");
  const aplicar = (x: Detalle) => {
    setD(x);
    if (x.dictamen) {
      setCrit({ zona_elegible: !!x.dictamen.criterios.zona_elegible, vegetacion_acorde: !!x.dictamen.criterios.vegetacion_acorde,
        recibe_otro_pago_ambiental: !!x.dictamen.criterios.recibe_otro_pago_ambiental,
        zona_prioritaria: !!x.dictamen.criterios.zona_prioritaria, sin_sobreposicion: !!x.dictamen.criterios.sin_sobreposicion,
        primera_vez: !!x.dictamen.criterios.primera_vez,
        observaciones_viabilidad: String(x.dictamen.criterios.observaciones_viabilidad ?? "") });
      setResultado(x.dictamen.resultado); setFundamento(x.dictamen.fundamento); setObservaciones(x.dictamen.observaciones);
    }
  };
  useEffect(() => { api.obtener<Detalle>(`/api/dictamenes/solicitudes/${id}`).then(aplicar).catch((e) => setMensaje(e.message)); }, [id]);
  const cuerpo = { criterios: crit, resultado, fundamento, observaciones };
  async function llamar(ruta: string, metodo: string, ok: string) {
    try { aplicar(await api.enviarJson<Detalle>(`/api/dictamenes/solicitudes/${id}/${ruta}`, cuerpo, metodo)); setMensaje(ok); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!d) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const emitido = d.dictamen?.estado === "emitido";
  const { contexto } = d;
  const auto = (clave: string) => <li key={clave}>{contexto.etiquetas[clave]}: <strong>{contexto.automaticos[clave] ? "Sí" : "No"}</strong></li>;
  return <div className="sprint2-page">
    <Link href="/dictamenes">← Dictámenes</Link>
    <p className="eyebrow">HU-11 · Rol: técnico dictaminador</p>
    <h1>Dictamen técnico · Folio {d.folio}</h1>
    <p className="nota">{d.programa} · {d.municipio}</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {!contexto.expediente_completo && <div className="s2-mensaje error"><strong>El expediente no está completo</strong>
      <ul>{contexto.pendientes.map((p) => <li key={p}>{p}</li>)}</ul></div>}
    <section className="tarjeta"><h2>Criterios técnicos</h2>
      <ul>{auto("superficie_coincide")}{auto("evidencia_fotografica")}</ul>
      {contexto.poligono && <p className="nota">Polígono: {contexto.poligono.superficie_calculada_ha.toFixed(4)} ha (declarada: {contexto.poligono.superficie_declarada_ha} ha){!contexto.poligono.elegible && ` · NO ELEGIBLE: ${contexto.poligono.motivo}`}</p>}
      {(["zona_elegible", "vegetacion_acorde"] as const).map((c) => (
        <label key={c} className="s2-check"><input type="checkbox" disabled={emitido} checked={crit[c]} onChange={(e) => setCrit({ ...crit, [c]: e.target.checked })} /> {contexto.etiquetas[c]}</label>))}
      <label className="s2-check"><input type="checkbox" disabled={emitido} checked={crit.recibe_otro_pago_ambiental}
        onChange={(e) => setCrit({ ...crit, recibe_otro_pago_ambiental: e.target.checked })} /> El predio ya recibe otro pago por servicios ambientales</label>
    </section>
    <section className="tarjeta"><h2>Viabilidad (se usa en el puntaje)</h2>
      <p className="nota">Quedan fijas al emitir el dictamen. Sin evidencia, el criterio no suma puntos.</p>
      {([["zona_prioritaria", "Zona prioritaria: alto potencial, parte alta de cuenca u origen de manantial"],
        ["sin_sobreposicion", "Sin sobreposición con otros apoyos"], ["primera_vez", "Primera vez: sin apoyo previo"]] as const).map(([c, t]) => (
        <label key={c} className="s2-check"><input type="checkbox" disabled={emitido} checked={crit[c]} onChange={(e) => setCrit({ ...crit, [c]: e.target.checked })} /> {t}</label>))}
      <label>Observaciones de viabilidad<textarea disabled={emitido} rows={2} value={crit.observaciones_viabilidad}
        onChange={(e) => setCrit({ ...crit, observaciones_viabilidad: e.target.value })} /></label>
    </section>
    <form className="formulario" onSubmit={(e) => e.preventDefault()}>
      <label>Resultado del dictamen
        <select disabled={emitido || crit.recibe_otro_pago_ambiental} value={crit.recibe_otro_pago_ambiental ? "no_procede" : resultado} onChange={(e) => setResultado(e.target.value)}>
          <option value="">Selecciona</option><option value="procede">Procede</option><option value="no_procede">No procede</option></select></label>
      <label>Fundamento<textarea disabled={emitido} rows={4} value={fundamento} onChange={(e) => setFundamento(e.target.value)} /></label>
      <label>Observaciones<textarea disabled={emitido} rows={3} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} /></label>
    </form>
    {d.dictamen?.restriccion && <p className="s2-mensaje error">Restricción registrada: {d.dictamen.restriccion}</p>}
    {!emitido && <div className="acciones">
      <button className="s2-boton secundario" onClick={() => llamar("borrador", "PUT", "Borrador guardado.")}>Guardar borrador</button>
      <button className="s2-boton primario" onClick={() => llamar("emitir", "POST", "Dictamen emitido.")}>Emitir dictamen</button></div>}
    {emitido && <>
      <p className="nota">Emitido el {new Date(d.dictamen!.emitido_en!).toLocaleString("es-MX")} · Resultado: <strong>{d.dictamen!.resultado === "procede" ? "Procede" : "No procede"}</strong></p>
      <VisorPdf ruta={`/api/dictamenes/solicitudes/${id}/archivo`} titulo="Dictamen técnico" nombreDescarga={`dictamen-${d.folio}.pdf`} alto="50vh" />
    </>}
  </div>;
}
export default function PaginaDictamen() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
