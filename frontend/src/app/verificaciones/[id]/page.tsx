"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";
import { RanurasFotos } from "@/compartido/RanurasFotos";

type Verificacion = { porcentaje_cumplimiento: string; minimo_requerido: string; cumple: boolean; observaciones: string; tiene_minuta: boolean };
type Visita = { tiene_acuse?: boolean; porcentaje_cumplimiento: string; observaciones: string; evidencias: number; visitada_en: string; fotos: { id: number; nombre: string; tipo_mime: string }[] };
type Informe = { entregado_en: string; extemporaneo: boolean; periodo_hasta: string | null; actividades: string; archivo_id: number;
  evidencias: { id: number; nombre: string; tipo_mime: string }[] };
const MAX_FOTOS = 3;
const COMPROBACIONES = ["Actividades coinciden con lo comprometido en el convenio", "Superficie verificada coincide con la reportada",
  "Evidencia fotográfica corresponde al predio"];

/** HU-21: mockups HU21 «Verificación de cumplimiento» y HU21b «Minuta de verificación y solicitud de pago». */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const [visita, setVisita] = useState<Visita | null>(null);
  const [v, setV] = useState<Verificacion | null | undefined>(undefined);
  const [marcas, setMarcas] = useState<boolean[]>(COMPROBACIONES.map(() => false));
  const [porcentaje, setPorcentaje] = useState("");
  const [observaciones, setObservaciones] = useState("");
  const [mensaje, setMensaje] = useState("");
  const [programa, setPrograma] = useState("");
  const [actividades, setActividades] = useState("");
  const [fotos, setFotos] = useState<File[]>([]);
  const [actividadesHechas, setActividadesHechas] = useState<Record<number, boolean>>({});
  const listaActividades = actividades.split("\n").map((t) => t.trim()).filter(Boolean);
  const [informe, setInforme] = useState<Informe | null>(null);
  useEffect(() => { api.obtener<{ informe: Informe | null }>(`/api/cumplimiento/solicitudes/${id}/informe`).then((r) => setInforme(r.informe)).catch(() => setInforme(null)); }, [id]);
  useEffect(() => { api.obtener<{ programa_clave: string; actividades: string; verificacion: Verificacion | null; visita: Visita | null }>(`/api/cumplimiento/solicitudes/${id}`).then((r) => { setPrograma(r.programa_clave); setActividades(r.actividades); setV(r.verificacion); setVisita(r.visita); if (r.visita) setPorcentaje(r.visita.porcentaje_cumplimiento); }).catch((e) => setMensaje(e.message)); }, [id]);
  async function registrarVisita() {
    if (!fotos.length) { setMensaje("Agrega de 1 a 3 fotos de la visita."); return; }
    const datos = new FormData();
    datos.append("porcentaje_cumplimiento", porcentaje); datos.append("observaciones", observaciones);
    fotos.forEach((f) => datos.append("evidencias", f));
    try { setVisita(await api.enviarFormulario<Visita>(`/api/cumplimiento/solicitudes/${id}/visita`, datos)); setMensaje("Visita registrada. La Delegación emitirá su resolución."); }
    catch (e) { setMensaje((e as Error).message); }
  }
  async function verificar() {
    const hechas = COMPROBACIONES.filter((_, i) => marcas[i]).map((t) => `✔ ${t}`).join("\n");
    const deContrato = listaActividades.filter((_, i) => actividadesHechas[i]).map((t) => `✔ Actividad: ${t}`).join("\n");
    const texto = [hechas, deContrato, observaciones].filter(Boolean).join("\n");
    try { setV(await api.enviarJson<Verificacion>(`/api/cumplimiento/solicitudes/${id}/verificacion`, { porcentaje_cumplimiento: porcentaje, observaciones: texto })); setMensaje("Verificación registrada y minuta emitida."); }
    catch (e) { setMensaje((e as Error).message); }
  }
  // Manejo Forestal Sustentable: no hay visita ni porcentaje; la Delegación acepta o devuelve la bitácora.
  const esMfs = programa === "manejo_forestal_sustentable";
  async function resolverEntregable(aceptar: boolean) {
    try {
      const r = await api.enviarJson<{ verificacion: Verificacion | null }>(`/api/cumplimiento/solicitudes/${id}/entregable`, { aceptar, observaciones });
      setV(r.verificacion); if (!aceptar) setInforme(null);
      setMensaje(aceptar ? "Entregable aceptado y minuta emitida." : "Entregable devuelto a la persona beneficiaria.");
    } catch (e) { setMensaje((e as Error).message); }
  }
  if (v === undefined) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  return <div className="sprint2-page">
    <Link href="/verificaciones">← Verificaciones</Link>
    <p className="eyebrow">HU-21 · Rol: Delegación Regional Forestal · Solicitud {id}</p>
    <h1>{v ? "Minuta de verificación y solicitud de pago" : "Verificación de cumplimiento"}</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {informe && <section className="tarjeta"><h2>{esMfs ? "Entregable: bitácora o resolutivo" : "Informe del beneficiario"}</h2>
      <p>Periodo: {informe.periodo_hasta ? `hasta ${fechaCorta(informe.periodo_hasta)}` : "—"} · Entregado el {fechaCorta(informe.entregado_en)}
        {informe.extemporaneo && " (extemporáneo)"} · Evidencias recibidas: {informe.evidencias.length}</p>
      {informe.actividades && <p className="nota">Actividades comprometidas: {informe.actividades}</p>}
      <VisorPdf ruta={`/api/cumplimiento/solicitudes/${id}/informe/archivos/${informe.archivo_id}`} titulo="Informe de actividades"
        nombreDescarga={`informe-${id}.pdf`} alto="45vh" />
      {!esMfs && <h3>Evidencias</h3>}
      <div className="acciones">{informe.evidencias.map((e) => {
        const ruta = `/api/cumplimiento/solicitudes/${id}/informe/archivos/${e.id}`;
        return <a key={e.id} href={ruta} target="_blank" rel="noreferrer" title={e.nombre}>
          {e.tipo_mime.startsWith("image/") ? <img src={ruta} alt={e.nombre} style={{ width: 160, height: 120, objectFit: "cover", borderRadius: 6 }} /> : e.nombre}</a>;
      })}</div>
    </section>}
    {actividades && <section className="tarjeta"><h2>Contrato</h2>
      <VisorPdf ruta={`/api/cumplimiento/solicitudes/${id}/contrato`} titulo="Contrato" nombreDescarga={`contrato-${id}.pdf`} alto="45vh" /></section>}
    {visita?.tiene_acuse && <section className="tarjeta"><h2>Minuta de la visita del técnico</h2>
      <VisorPdf ruta={`/api/cumplimiento/solicitudes/${id}/visita/minuta`} titulo="Minuta de la visita" nombreDescarga={`minuta-visita-${id}.pdf`} alto="45vh" /></section>}
    {visita && <section className="tarjeta"><h2>Visita del técnico de campo</h2>
      <p>Cumplimiento reportado: <strong>{visita.porcentaje_cumplimiento} %</strong> · Evidencias: {visita.evidencias} · {fechaCorta(visita.visitada_en)}</p>
      {visita.observaciones && <p className="nota">{visita.observaciones}</p>}
      <RanurasFotos maximo={MAX_FOTOS} enlazar fotos={(visita.fotos ?? []).map((f) => ({ clave: f.id, nombre: f.nombre,
        src: `/api/cumplimiento/solicitudes/${id}/visita/archivos/${f.id}` }))} /></section>}
    {!v && !esMfs && tiene("cumplimiento.visitar") && !visita && <section className="tarjeta"><h2>Registrar visita (etapa 1)</h2>
      {actividades && <label className="s2-campo">Actividades comprometidas en el contrato<textarea readOnly rows={3} value={actividades} /></label>}
      <label className="s2-campo">Porcentaje de cumplimiento (0 a 100)<input inputMode="decimal" value={porcentaje} onChange={(e) => setPorcentaje(e.target.value)} /></label>
      <label className="s2-campo">Reporte y observaciones<textarea rows={3} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} /></label>
      <span className="s2-etiqueta-campo">Evidencia fotográfica (de 1 a {MAX_FOTOS} fotos, JPG o PNG)</span>
      <RanurasFotos maximo={MAX_FOTOS} rotulo="Foto" fotos={fotos.map((f, i) => ({ clave: `${i}-${f.name}-${f.lastModified}`, nombre: f.name, archivo: f }))}
        alAgregar={(a, sobran) => { setFotos([...fotos, ...a]); if (sobran) setMensaje("Solo caben 3 fotos."); }} alQuitar={(i) => setFotos(fotos.filter((_, j) => j !== i))} />
      <button type="button" className="s2-boton primario" onClick={() => void registrarVisita()}>Registrar visita</button></section>}
    {!v && !tiene("cumplimiento.verificar") ? null : !v && esMfs ? <section className="tarjeta"><h2>Revisión del entregable</h2>
      {!informe ? <p className="s2-vacio">La persona beneficiaria todavía no envía su entregable.</p> : <>
        <label className="s2-campo">Observaciones (obligatorias al devolver)<textarea rows={3} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} /></label>
        <div className="acciones">
          <button type="button" className="s2-boton secundario" onClick={() => void resolverEntregable(false)}>Devolver</button>
          <button type="button" className="s2-boton primario" onClick={() => void resolverEntregable(true)}>Aceptar entregable</button></div>
      </>}
    </section> : !v ? <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Verificación en campo</h2>
        {COMPROBACIONES.map((t, i) => <label key={t} className="s2-check"><input type="checkbox" checked={marcas[i]}
          onChange={(e) => setMarcas(marcas.map((m, j) => (j === i ? e.target.checked : m)))} /> {t}</label>)}
        <label className="s2-campo">Observaciones<textarea rows={3} value={observaciones} onChange={(e) => setObservaciones(e.target.value)} /></label>
      </section>
      {listaActividades.length > 0 && <section className="tarjeta"><h2>Checklist de actividades del contrato</h2>
        {listaActividades.map((t, i) => <label key={`${i}-${t}`} className="s2-check"><input type="checkbox" checked={!!actividadesHechas[i]}
          onChange={(e) => setActividadesHechas({ ...actividadesHechas, [i]: e.target.checked })} /> {t}</label>)}
      </section>}
      <section className="tarjeta"><h2>Resultado</h2>
        <label className="s2-campo">Porcentaje de cumplimiento (0 a 100)<input inputMode="decimal" value={porcentaje} onChange={(e) => setPorcentaje(e.target.value)} /></label>
        <p className="nota">Mínimos de referencia: RHF 70 %, PS 100 %, CC 70 %{programa === "servicios_ambientales_hidrologicos" && ", SAH 70 % (provisional)"}. Cumple o No cumple se determina contra ese mínimo; por debajo se abre un posible incumplimiento y no se solicita el pago.</p>
        <div className="acciones"><button className="s2-boton primario" onClick={() => void verificar()}>Registrar verificación</button></div>
      </section>
    </div> : <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Minuta firmada</h2>
        {v.tiene_minuta ? <VisorPdf ruta={`/api/cumplimiento/solicitudes/${id}/minuta`} titulo="Minuta" nombreDescarga={`minuta-${id}.pdf`} alto="45vh" /> : <p className="s2-vacio">Sin minuta.</p>}
        <p className="nota">Estado de la minuta: {v.tiene_minuta ? "Emitida" : "Pendiente"}</p></section>
      <section className="tarjeta"><h2>Solicitud de pago</h2>
        <p>Verificación: <span className={`s2-etiqueta ${v.cumple ? "s2-exito" : "s2-error"}`}>{v.cumple ? "Cumple" : "No cumple"}</span></p>
        <p>Cumplimiento {v.porcentaje_cumplimiento} % frente al mínimo de {v.minimo_requerido} %.</p>
        <p className="nota">{v.cumple ? "Se solicitó el pago final." : "Queda como posible incumplimiento: no se solicita el pago."}</p>
        {v.observaciones && <p className="nota">{v.observaciones}</p>}
      </section>
    </div>}
    <p className="nota">Verifica: HU-21-CA-1 · HU-21-CA-2 · Servicios: SRV-05, SRV-07</p>
  </div>;
}
export default function PaginaVerificacion() { return <ProtegidaPorSesion permisos={["cumplimiento.verificar", "cumplimiento.visitar"]}><Contenido /></ProtegidaPorSesion>; }
