"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Actividad = { clave: string; texto: string; obligatoria: boolean; marcada: boolean };
type Grupo = { titulo: string; minimo: number; actividades: Actividad[] };
type Contrato = { actividades_opciones: Grupo[]; actividades_otras: string; id: number; folio: string; programa: string; programa_clave: string; nombre: string; estado: string; estado_solicitud: string;
  superficie_ha: string; monto_total: string; actividades: string; observaciones_juridico: string; fecha_limite_firma: string | null;
  dias_habiles_restantes: number | null; fecha_fin: string | null; firmado_en: string | null; motivo_rechazo_firma: string;
  tiene_archivo: boolean; tiene_firmado: boolean; archivo_id: number | null; archivo_firmado_id: number | null };

const ESTADO: Record<string, string> = { borrador: "Borrador", en_revision: "En revisión jurídica", observado: "Observado",
  liberado: "Pendiente de firma", firma_cargada: "Firma cargada, pendiente de validar", firmado: "Firmado", vencido: "Vencido (baja)" };

/** HU-17 (mockups HU17 «Convenio o contrato con el beneficiario» y HU17b «Revisión jurídica del contrato»)
 *  y HU-18 (mockup HU18 «Registro del convenio firmado»). */
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const [c, setC] = useState<Contrato | null>(null);
  const [actividades, setActividades] = useState<string[]>([]);
  const [otras, setOtras] = useState("");
  const [texto, setTexto] = useState("");
  const [mensaje, setMensaje] = useState("");
  const aplicar = (x: Contrato) => { setC(x); setOtras(x.actividades_otras);
    setActividades(x.actividades_opciones.flatMap((g) => g.actividades).filter((a) => a.marcada).map((a) => a.clave)); };
  useEffect(() => { api.obtener<Contrato>(`/api/contratos/${id}`).then(aplicar).catch((e) => setMensaje(e.message)); }, [id]);
  async function llamar(ruta: string, cuerpo: unknown, ok: string, metodo = "POST") {
    try { aplicar(await api.enviarJson<Contrato>(`/api/contratos/${id}${ruta}`, cuerpo, metodo)); setMensaje(ok); setTexto(""); }
    catch (e) { setMensaje((e as Error).message); }
  }
  const marcar = (clave: string, si: boolean) =>
    setActividades((antes) => si ? [...antes, clave] : antes.filter((x) => x !== clave));
  /** «Generar convenio» guarda primero lo marcado en las actividades y después lo envía a Jurídica. */
  async function generar() {
    try {
      await api.enviarJson<Contrato>(`/api/contratos/${id}`, { actividades, otras }, "PUT");
      aplicar(await api.enviarJson<Contrato>(`/api/contratos/${id}/enviar`, undefined));
      setMensaje("Convenio generado y enviado a revisión jurídica."); setTexto("");
    } catch (e) { setMensaje((e as Error).message); }
  }
  if (!c) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  // La versión del PDF va en la ruta: al guardar se arma un PDF nuevo y el visor debe recargarse.
  const pdf = `/api/contratos/${id}/archivo?v=${c.archivo_id ?? 0}`;
  const editable = (c.estado === "borrador" || c.estado === "observado") && tiene("contratos.elaborar");
  const revision = c.estado === "en_revision" && tiene("contratos.revisar");
  const firma = c.estado === "firma_cargada" || c.estado === "firmado";
  const titulo = revision ? "Revisión jurídica del contrato" : firma ? "Registro del convenio firmado" : "Convenio o contrato con el beneficiario";
  const cas = firma ? "HU-18-CA-1 · HU-18-CA-2" : "HU-17-CA-1 · HU-17-CA-2";
  return <div className="sprint2-page">
    <Link href="/contratos">← Contratos</Link>
    <p className="eyebrow">{firma ? "HU-18" : "HU-17"} · Folio {c.folio}</p>
    <h1>{titulo}</h1>
    {firma ? <p className="nota">Estado: <strong>{ESTADO[c.estado]}</strong></p> : <p className="nota">{c.programa} · Estado: <strong>{c.estado === "liberado" && c.motivo_rechazo_firma
      ? "Firma rechazada, la persona beneficiaria debe corregirla y subirla de nuevo" : ESTADO[c.estado] ?? c.estado}</strong></p>}
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {c.observaciones_juridico && <div className="s2-mensaje error">Observaciones de Jurídica: {c.observaciones_juridico}</div>}
    {c.motivo_rechazo_firma && <div className="s2-mensaje error">Firma rechazada: {c.motivo_rechazo_firma}</div>}

    {firma ? <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Documento firmado</h2>
        {c.tiene_firmado ? <VisorPdf ruta={`/api/contratos/${id}/archivo-firmado?v=${c.archivo_firmado_id ?? 0}`} titulo="Contrato firmado" nombreDescarga={`contrato-firmado-${c.folio}.pdf`} alto="45vh" />
          : <p className="s2-vacio">Todavía no se carga el contrato firmado.</p>}</section>
      <section className="tarjeta">
        <h2>Firmantes</h2>
        <p>Beneficiario: {c.nombre}</p>
        <p>Representante de PROBOSQUE</p>
        {c.estado === "firma_cargada" && tiene("contratos.validar_firma") && <>
          <label className="s2-campo">Motivo (obligatorio para rechazar)<input value={texto} onChange={(e) => setTexto(e.target.value)} /></label>
          <div className="acciones">
            <button className="s2-boton secundario" onClick={() => void llamar("/validar-firma", { aceptar: false, motivo: texto }, "Firma rechazada.")}>Rechazar firma</button>
            <button className="s2-boton primario" onClick={() => void llamar("/validar-firma", { aceptar: true }, "Firma registrada: la solicitud queda contratada.")}>Registrar firma</button>
          </div></>}
        {c.estado === "firmado" && <p className="nota">Contrato firmado. Vigencia hasta {fechaCorta(c.fecha_fin)}.</p>}
      </section>
    </div> : revision ? <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Visor del contrato</h2>
        {c.tiene_archivo && <VisorPdf ruta={pdf} titulo="Contrato" nombreDescarga={`contrato-${c.folio}.pdf`} alto="55vh" />}</section>
      <section className="tarjeta">
        <label className="s2-campo">Observaciones<textarea rows={10} value={texto} onChange={(e) => setTexto(e.target.value)} /></label>
        <div className="acciones">
          <button className="s2-boton secundario" onClick={() => void llamar("/observar", { observaciones: texto }, "Contrato devuelto con observaciones.")}>Devolver con observaciones</button>
          <button className="s2-boton primario" onClick={() => void llamar("/liberar", undefined, "Contrato liberado: la persona beneficiaria ya puede firmarlo.")}>Liberar para firma</button>
        </div></section>
    </div> : <div className="s2-rejilla dos">
      <section className="tarjeta"><h2>Vista previa del documento</h2>
        {c.tiene_archivo ? <VisorPdf ruta={pdf} titulo="Contrato" nombreDescarga={`contrato-${c.folio}.pdf`} alto="45vh" recargar={!editable}
          extra={editable && <button type="button" className="s2-boton secundario"
            onClick={() => void llamar("", { actividades, otras }, "Borrador regenerado con las actividades y la fecha de hoy.", "PUT")}>Regenerar borrador</button>} />
          : <p className="s2-vacio">Se genera al elaborar el convenio.</p>}</section>
      <section className="tarjeta"><h2>Datos que se insertan</h2>
        <p>Beneficiario: {c.nombre}</p>
        <p>Monto autorizado: {dinero(c.monto_total)}</p>
        <p>Vigencia del convenio: {c.fecha_fin ? `hasta ${fechaCorta(c.fecha_fin)}` : "se fija al firmarse"}</p>
        <p>Plantilla: {c.programa}</p>
        {editable ? <>
          {c.actividades_opciones.map((g) => {
            const [nombre, nota] = g.titulo.split(" · ");
            return <fieldset key={g.titulo} className="s2-actividades">
              <legend>{nombre}</legend>
              {nota && <p className="s2-nota">{nota}</p>}
              {g.minimo > 0 && <p className="s2-nota">Marca al menos {g.minimo} además de las obligatorias.</p>}
              <div className="s2-actividades-rejilla">{g.actividades.map((a) =>
                <label key={a.clave} className={a.obligatoria ? "obligatoria" : undefined}>
                  <input type="checkbox" disabled={a.obligatoria} checked={actividades.includes(a.clave)}
                    onChange={(e) => marcar(a.clave, e.target.checked)} />
                  <span>{a.texto}{a.obligatoria && <em> (obligatoria)</em>}</span></label>)}</div>
            </fieldset>;
          })}
          <label className="s2-campo">Otras actividades (opcional, una por renglón)
            <textarea rows={3} maxLength={1000} value={otras} onChange={(e) => setOtras(e.target.value)} /></label>
        </>
          : <><p>Actividades:</p><ul>{c.actividades.split("\n").map((a) => <li key={a}>{a}</li>)}</ul></>}
        {editable && <div className="acciones">
          <button className="s2-boton primario" onClick={() => void generar()}>Generar convenio</button>
        </div>}
        {c.estado === "liberado" && <p className="nota">Pendiente de firma. Fecha límite: {fechaCorta(c.fecha_limite_firma)}
          {c.dias_habiles_restantes !== null && ` (${c.dias_habiles_restantes} días hábiles restantes)`}</p>}
      </section>
    </div>}
    {c && c.programa_clave === "restauracion_hidrologico_forestal" && <section className="tarjeta">
      <h2>Proyecto PTRFI de la persona beneficiaria</h2>
      <p className="nota">Proyecto Técnico de Restauración Forestal Integral entregado con la solicitud. El contrato obliga a cumplir con su anexo.</p>
      <VisorPdf ruta={`/api/contratos/${c.id}/ptrfi`} titulo="Proyecto PTRFI" nombreDescarga={`ptrfi-${c.folio}.pdf`} alto="60vh" />
    </section>}
    <p className="nota">Verifica: {cas} · Servicios: SRV-06, SRV-07</p>
  </div>;
}
export default function PaginaContrato() { return <ProtegidaPorSesion permiso="contratos.ver"><Contenido /></ProtegidaPorSesion>; }
