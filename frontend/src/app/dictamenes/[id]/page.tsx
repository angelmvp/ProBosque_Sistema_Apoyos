"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

import type { Zonas } from "../../poligonos/[id]/MapaPredio";

// Leaflet necesita el navegador: el mapa no se genera en el servidor.
const MapaPredio = dynamic(() => import("../../poligonos/[id]/MapaPredio"), { ssr: false,
  loading: () => <div className="s2-mapa-predio vacio">Cargando mapa…</div> });

type Evidencia = { id: number; url: string; nombre: string; tipo_mime: string };
type Detalle = {
  folio: string | null; programa: string; municipio: string;
  contexto: { expediente_completo: boolean; pendientes: string[]; automaticos: Record<string, boolean>; etiquetas: Record<string, string>; fundamento_legal: string; fundamento_manual_activo: boolean;
    poligono: { vertices: { lat: number; lon: number }[]; superficie_calculada_ha: number; superficie_declarada_ha: number | null;
      diferencia_porcentaje: number | null; elegible: boolean; motivo: string; capturado_en: string | null } | null;
    visita: { estado: string; cerrada_en: string | null; tecnico: string; evidencias: Evidencia[];
      diagnostico: { cobertura?: string; accesibilidad?: string; observaciones?: string } } | null;
    declarado: { predio: string; localidad: string; codigo_postal: string; municipio: string; superficie_ha: string };
    recepcion: { observacion: string; recibida_en: string; receptor: string } | null;
    sah: { cuencas: { clave: string; nombre: string }[];
      criterios: { clave: string; criterio: string; opciones: { clave: string; nombre: string }[] }[] } | null };
  dictamen: { estado: string; resultado: string; fundamento: string; observaciones: string; restriccion: string; emitido_en: string | null;
    criterios: Record<string, boolean | string> & { sah?: Record<string, string> } } | null;
};

const fechaHora = (iso: string | null | undefined) => (iso ? new Date(iso).toLocaleString("es-MX") : "—");
const SiNo = ({ ok }: { ok: boolean }) => <span className={`s2-etiqueta ${ok ? "s2-exito" : "s2-aviso"}`}>{ok ? "Sí" : "No"}</span>;

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<Detalle | null>(null);
  const [zonas, setZonas] = useState<Zonas | null>(null);
  const [crit, setCrit] = useState({ zona_elegible: false, vegetacion_acorde: false, recibe_otro_pago_ambiental: false,
    zona_prioritaria: false, sin_sobreposicion: false, primera_vez: false, observaciones_viabilidad: "" });
  const [cuenca, setCuenca] = useState("");
  const [sah, setSah] = useState<Record<string, string>>({});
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
      setCuenca(String(x.dictamen.criterios.cuenca ?? "")); setSah((x.dictamen.criterios.sah ?? {}) as Record<string, string>);
      setResultado(x.dictamen.resultado); setFundamento(x.dictamen.fundamento); setObservaciones(x.dictamen.observaciones);
    }
  };
  useEffect(() => {
    api.obtener<Detalle>(`/api/dictamenes/solicitudes/${id}`).then(aplicar).catch((e) => setMensaje(e.message));
    api.obtener<Zonas>(`/api/poligonos/solicitudes/${id}/zona`).then(setZonas).catch(() => setZonas({ municipio: null, cercana: null }));
  }, [id]);
  const cuerpo = { criterios: { ...crit, cuenca, sah }, resultado, fundamento, observaciones };
  async function llamar(ruta: string, metodo: string, ok: string) {
    try { aplicar(await api.enviarJson<Detalle>(`/api/dictamenes/solicitudes/${id}/${ruta}`, cuerpo, metodo)); setMensaje(ok); }
    catch (e) { setMensaje((e as Error).message); }
  }
  if (!d) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const emitido = d.dictamen?.estado === "emitido";
  const { contexto } = d;
  const { poligono, visita, declarado, recepcion } = contexto;
  const vertices = (poligono?.vertices ?? []).map((v) => ({ lat: String(v.lat), lon: String(v.lon) }));
  const casilla = (c: "zona_elegible" | "vegetacion_acorde") => <label key={c} className="s2-check s2-checklist-recepcion">
    <input type="checkbox" disabled={emitido} checked={crit[c]} onChange={(e) => setCrit({ ...crit, [c]: e.target.checked })} /> {contexto.etiquetas[c]}</label>;
  // Superficie y evidencia se calculan del polígono y la visita: no son casillas, solo muestran el resultado.
  const auto = (c: string) => <div key={c} className="s2-dictamen-automatico">
    <span>{contexto.etiquetas[c]}</span><SiNo ok={!!contexto.automaticos[c]} /></div>;
  return <div className="sprint2-page s2-dictamen-ancha">
    <Link href="/dictamenes">← Dictámenes</Link>
    <p className="eyebrow">HU-11 · Rol: Técnico dictaminador · Folio {d.folio}</p>
    <h1>Dictamen técnico</h1>
    <p className="nota">{d.programa} · {d.municipio}</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {!contexto.expediente_completo && <div className="s2-mensaje error"><strong>El expediente no está completo</strong>
      <ul>{contexto.pendientes.map((p) => <li key={p}>{p}</li>)}</ul></div>}

    {/* Pedido del equipo: un solo panel; comentarios de las revisiones a la izquierda, comparación y visita a la derecha. */}
    <section className="tarjeta s2-dictamen-seccion"><h2>Revisión del expediente</h2>
      <div className="s2-dictamen-panel">
        <div className="s2-dictamen-panel-izq"><h3>Comentarios de las revisiones</h3>
      <div className="s2-dictamen-comentario"><strong>Recepción · Delegación</strong>
        {recepcion ? <><span className="s2-nota">{recepcion.receptor} · {fechaHora(recepcion.recibida_en)}</span>
          <p>{recepcion.observacion || "Sin comentarios."}</p></> : <p className="s2-nota">Sin recepción registrada.</p>}</div>
      <div className="s2-dictamen-comentario"><strong>Visita técnica · Diagnóstico</strong>
        {visita ? <><span className="s2-nota">{visita.tecnico} · {fechaHora(visita.cerrada_en)}</span>
          <p>{visita.diagnostico.observaciones || "Sin comentarios."}</p></> : <p className="s2-nota">Sin visita registrada.</p>}</div>
        </div>
        <div className="s2-dictamen-panel-der"><h3>Comparación: solicitud contra polígono levantado</h3>
      <div className="s2-dictamen-comparacion">
        <div>
          {poligono ? <MapaPredio vertices={vertices} zonas={zonas} mostrarMunicipio mostrarCercana ajustar={1} soloLectura />
            : <div className="s2-mapa-predio vacio">Todavía no hay polígono capturado.</div>}
          <p className="s2-nota">Amarillo: polígono capturado. Azul: municipio {zonas?.municipio?.nombre ?? declarado.municipio}.
            {zonas?.cercana && ` Naranja: ${zonas.cercana.tipo} ${zonas.cercana.nombre}.`}</p>
        </div>
        <table className="s2-tabla s2-dictamen-tabla">
          <thead><tr><th>Dato</th><th>En la solicitud</th><th>Levantado en campo</th></tr></thead>
          <tbody>
            <tr><td>Superficie</td><td>{declarado.superficie_ha || "—"} ha</td>
              <td>{poligono ? <>{poligono.superficie_calculada_ha.toFixed(4)} ha
                {poligono.diferencia_porcentaje != null && ` (diferencia ${Number(poligono.diferencia_porcentaje).toFixed(2)} %)`}{" "}
                <SiNo ok={!!contexto.automaticos.superficie_coincide} /></> : "—"}</td></tr>
            <tr><td>Municipio</td><td>{declarado.municipio}</td>
              <td>{poligono ? <>{poligono.elegible ? "Polígono elegible" : `No elegible: ${poligono.motivo}`} <SiNo ok={poligono.elegible} /></> : "—"}</td></tr>
            <tr><td>Localidad</td><td>{declarado.localidad || "—"}</td><td>{zonas?.cercana ? `${zonas.cercana.tipo} ${zonas.cercana.nombre} (en el mapa)` : "—"}</td></tr>
            <tr><td>Código postal del predio</td><td>{declarado.codigo_postal || "—"}</td><td>—</td></tr>
            <tr><td>Predio</td><td>{declarado.predio || "—"}</td><td>{poligono ? `${poligono.vertices.length} vértices · capturado el ${fechaHora(poligono.capturado_en)}` : "—"}</td></tr>
          </tbody>
        </table>
      </div>
          <h3>Visita técnica</h3>
      {!visita ? <p className="s2-nota">Sin visita registrada.</p> : <>
        <dl className="s2-lista-datos s2-dictamen-datos">
          <div><dt>Técnico de campo</dt><dd>{visita.tecnico || "—"}</dd></div>
          <div><dt>Cerrada el</dt><dd>{fechaHora(visita.cerrada_en)}</dd></div>
          <div><dt>Cobertura vegetal</dt><dd>{visita.diagnostico.cobertura || "—"}</dd></div>
          <div><dt>Accesibilidad</dt><dd>{visita.diagnostico.accesibilidad || "—"}</dd></div>
        </dl>
        <h4>Evidencia fotográfica ({visita.evidencias.length})</h4>
        {visita.evidencias.length ? <ul className="s2-dictamen-fotos">{visita.evidencias.map((ev, i) => <li key={ev.id}>
          <a href={ev.url} target="_blank" rel="noreferrer" title="Abrir en otra pestaña">
            {ev.tipo_mime.startsWith("image/") ? <img src={ev.url} alt={`Evidencia ${i + 1}`} /> : <span className="s2-dictamen-archivo">{ev.nombre || `Evidencia ${i + 1}`}</span>}
          </a><span className="s2-nota">Evidencia {i + 1}</span></li>)}</ul>
          : <p className="s2-nota">Sin evidencias.</p>}
      </>}
        </div>
      </div>
    </section>

    <div className="s2-dictamen-columnas">
      <div className="s2-dictamen-izquierda">
        <section className="tarjeta"><h2>Criterios técnicos (por confirmar con el programa)</h2>
          {auto("superficie_coincide")}{auto("evidencia_fotografica")}
          {casilla("zona_elegible")}{casilla("vegetacion_acorde")}
          <label className="s2-check s2-checklist-recepcion"><input type="checkbox" disabled={emitido} checked={crit.recibe_otro_pago_ambiental}
            onChange={(e) => setCrit({ ...crit, recibe_otro_pago_ambiental: e.target.checked })} /> El predio ya recibe otro pago por servicios ambientales</label>
        </section>
        {contexto.sah ? <section className="tarjeta"><h2>Cuenca y puntaje (Reglas de Operación SAH)</h2>
          <p className="nota">La cuenca define la tarifa por hectárea. Todo queda fijo al emitir el dictamen.</p>
          <label className="s2-campo">Cuenca del predio
            <select disabled={emitido} value={cuenca} onChange={(e) => setCuenca(e.target.value)}>
              <option value="">Selecciona</option>{contexto.sah.cuencas.map((c) => <option key={c.clave} value={c.clave}>{c.nombre}</option>)}
            </select></label>
          {contexto.sah.criterios.map((c) => <label key={c.clave} className="s2-campo">{c.criterio}
            <select disabled={emitido} value={sah[c.clave] ?? ""} onChange={(e) => setSah({ ...sah, [c.clave]: e.target.value })}>
              <option value="">Selecciona</option>{c.opciones.map((o) => <option key={o.clave} value={o.clave}>{o.nombre}</option>)}
            </select></label>)}
        </section> : <section className="tarjeta"><h2>Viabilidad (se usa en el puntaje)</h2>
          <p className="nota">Quedan fijas al emitir el dictamen. Sin evidencia, el criterio no suma puntos.</p>
          {([["zona_prioritaria", "Zona prioritaria: alto potencial, parte alta de cuenca u origen de manantial"],
            ["sin_sobreposicion", "Sin sobreposición con otros apoyos"], ["primera_vez", "Primera vez: sin apoyo previo"]] as const).map(([c, t]) => (
            <label key={c} className="s2-check s2-checklist-recepcion"><input type="checkbox" disabled={emitido} checked={crit[c]} onChange={(e) => setCrit({ ...crit, [c]: e.target.checked })} /> {t}</label>))}
          <label>Observaciones de viabilidad<textarea disabled={emitido} rows={2} value={crit.observaciones_viabilidad}
            onChange={(e) => setCrit({ ...crit, observaciones_viabilidad: e.target.value })} /></label>
        </section>}
      </div>
      <section className="tarjeta"><h2>Resultado</h2>
        <form className="formulario" onSubmit={(e) => e.preventDefault()}>
          <label>Dictamen
            <select disabled={emitido || crit.recibe_otro_pago_ambiental} value={crit.recibe_otro_pago_ambiental ? "no_procede" : resultado} onChange={(e) => setResultado(e.target.value)}>
              <option value="">Selecciona</option><option value="procede">Procede</option><option value="no_procede">No procede</option></select></label>
          {/* Pedido del equipo: la regla del otro pago ambiental (HU-11-CA-2) a la vista junto al dictamen. */}
          <p className={crit.recibe_otro_pago_ambiental ? "s2-mensaje error" : "s2-nota"}>
            <strong>Regla:</strong> si el predio ya recibe otro pago por servicios ambientales, el dictamen no puede proceder:
            se emite como «No procede».{crit.recibe_otro_pago_ambiental && " Marcaste esa casilla, así que el resultado queda fijo en «No procede»."}</p>
          {/* Corrección del profesor: el fundamento legal va en el dictamen. El escrito a mano está apagado. */}
          <p className="s2-nota"><strong>Fundamento legal:</strong> {contexto.fundamento_legal}</p>
          {contexto.fundamento_manual_activo && <label>Fundamento<textarea disabled={emitido} rows={4} value={fundamento}
            onChange={(e) => setFundamento(e.target.value)} /></label>}
          <label>Observaciones<textarea disabled={emitido} rows={5} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} /></label>
        </form>
        {d.dictamen?.restriccion && <p className="s2-mensaje error">Restricción registrada: {d.dictamen.restriccion}</p>}
        {!emitido && <div className="acciones s2-acciones-cierre">
          <button className="s2-boton secundario" onClick={() => llamar("borrador", "PUT", "Borrador guardado.")}>Guardar borrador</button>
          <button className="s2-boton primario" onClick={() => llamar("emitir", "POST", "Dictamen emitido.")}>Emitir dictamen</button></div>}
        {emitido && <p className="nota s2-acciones-cierre">Emitido el {fechaHora(d.dictamen!.emitido_en)} · Resultado: <strong>{d.dictamen!.resultado === "procede" ? "Procede" : "No procede"}</strong></p>}
      </section>
    </div>
    {emitido && <VisorPdf ruta={`/api/dictamenes/solicitudes/${id}/archivo`} titulo="Dictamen técnico" nombreDescarga={`dictamen-${d.folio}.pdf`} alto="50vh" />}
  </div>;
}
export default function PaginaDictamen() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
