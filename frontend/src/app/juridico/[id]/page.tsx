"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type Marcas = {
  resultado: string; motivo: string; observaciones: string; estado: string; emitido_en: string | null;
  en_listado_incumplidos: boolean; tiene_adeudo: boolean; litigio_predio: boolean; documentos_sin_validez: boolean;
  sancion_profepa: boolean;
  acredita_propiedad: boolean; identidad_coincide: boolean; representacion_acreditada: boolean; sin_controversia: boolean;
};
type DocumentoLegal = { clave: string; numero: number | null; nombre: string; criterio: string; aplica: boolean;
  archivo_nombre: string | null; url_archivo: string | null };
type Detalle = {
  folio: string | null; programa: string; municipio: string; estado_solicitud: string;
  contexto: { dictamen_tecnico_previo: string; marcas_de_oficio: Record<string, boolean>; aviso_profepa: string; fundamento_legal: string; fundamento_manual_activo: boolean;
    impedimentos: Record<string, string>; acreditaciones: Record<string, string>; acreditaciones_aplican: Record<string, boolean>;
    documentos_legales: DocumentoLegal[];
    coincidencias: { nombre: string; tipo: string; motivo: string; identificador: string }[] };
  dictamen: Marcas;
};

function esImagen(nombre: string | null | undefined) {
  return !!nombre && /\.(jpe?g|png)$/i.test(nombre);
}

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const { tiene } = useSesion();
  const puedeDictaminar = tiene("juridico.dictaminar");
  const [d, setD] = useState<Detalle | null>(null);
  const [f, setF] = useState<Marcas | null>(null);
  const [visto, setVisto] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState("");
  const aplicar = (x: Detalle) => {
    setD(x); setF(x.dictamen);
    setVisto((v) => v ?? x.contexto.documentos_legales.find((doc) => doc.url_archivo)?.clave ?? null);
  };
  useEffect(() => { api.obtener<Detalle>(`/api/juridico/solicitudes/${id}`).then(aplicar).catch((e) => setMensaje(e.message)); }, [id]);
  async function llamar(ruta: "" | "/emitir", metodo: string, ok: string) {
    try { aplicar(await api.enviarJson<Detalle>(`/api/juridico/solicitudes/${id}${ruta}`, f, metodo)); setMensaje(ok); }
    catch (e) {
      const campos = e instanceof ErrorApi ? e.campos.map((c) => c.mensaje).join(" ") : "";
      setMensaje(`${(e as Error).message}${campos ? ` ${campos}` : ""}`);
    }
  }
  if (!d || !f) return <div className="sprint2-page"><p>{mensaje || "Cargando…"}</p></div>;
  const emitido = f.estado === "emitido";
  const bloqueado = emitido || !puedeDictaminar;
  const hayImpedimento = Object.keys(d.contexto.impedimentos).some((c) => f[c as keyof Marcas]);
  const etiqueta = (r: string) => (r === "procedente" ? "Procede" : "No procede");
  // Si se quita una marca que el sistema precargó del catálogo, el backend exige explicarlo (HU-12).
  const corrigeOficio = Object.entries(d.contexto.marcas_de_oficio).some(([c, v]) => v && !f[c as keyof Marcas]);
  const aplican = d.contexto.acreditaciones_aplican;
  const faltanAcreditaciones = Object.keys(d.contexto.acreditaciones).filter((c) => aplican[c] && !f[c as keyof Marcas]);
  const fila = "s2-check s2-checklist-recepcion";

  // Pedido del equipo: los documentos legales del expediente a la vista, como en el dictamen técnico (HU-11).
  const docs = d.contexto.documentos_legales;
  const conArchivo = docs.filter((doc) => doc.url_archivo);
  const actual = docs.find((doc) => doc.clave === visto) ?? null;
  const posicion = conArchivo.findIndex((doc) => doc.clave === visto);
  const mover = (paso: number) => {
    if (!conArchivo.length) return;
    setVisto(conArchivo[(posicion + paso + conArchivo.length) % conArchivo.length].clave);
  };
  const docsDe = (criterio: string) => docs.filter((doc) => doc.criterio === criterio);
  const nombreDoc = (doc: DocumentoLegal) => `${doc.numero ? `${doc.numero}. ` : ""}${doc.nombre}`;

  // Orden del mockup HU12: revisión legal a la izquierda y resultado a la derecha.
  return <div className="sprint2-page s2-dictamen-ancha">
    <Link href="/juridico">← Dictamen jurídico</Link>
    <p className="eyebrow">HU-12 · Rol: Jurídico · Folio {d.folio}</p>
    <h1>Dictamen jurídico</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {d.contexto.coincidencias.length > 0 && <div className="s2-mensaje error"><strong>Coincidencias en el catálogo de incumplidos</strong>
      <ul>{d.contexto.coincidencias.map((c) => <li key={c.identificador}>{c.nombre} · {c.tipo}: {c.motivo}</li>)}</ul></div>}

    <section className="tarjeta s2-dictamen-seccion"><h2>Documentos legales del expediente</h2>
      <div className="s2-dictamen-comparacion">
        <div>
          {Object.entries(d.contexto.acreditaciones).filter(([c]) => docsDe(c).length > 0).map(([c, t]) => <div key={c}>
            <h4>{t}</h4>
            {/* Pedido del equipo: todo el renglón abre el documento en el visor. */}
            {docsDe(c).map((doc) => doc.url_archivo
              ? <button type="button" key={doc.clave} onClick={() => setVisto(doc.clave)}
                  className={`s2-documento-revision s2-documento-clic${visto === doc.clave ? " activo" : ""}`}>
                  <div><strong>{nombreDoc(doc)}</strong><p>{doc.archivo_nombre}</p></div>
                  <span className="s2-enlace">Ver en el visor</span>
                </button>
              : <div key={doc.clave} className="s2-documento-revision">
                  <div><strong>{nombreDoc(doc)}</strong><p>Sin archivo</p></div>
                  <span className="s2-etiqueta s2-error">Falta documento</span>
                </div>)}
          </div>)}
          {!docs.length && <p className="s2-nota">La solicitud no tiene documentos legales.</p>}
        </div>
        <div className="s2-visor s2-visor-juridico">
          {conArchivo.length > 0 && <div className="s2-visor-navegacion">
            <strong>{actual ? nombreDoc(actual) : "—"}</strong>
            <div className="acciones">
              <button type="button" className="s2-boton secundario" aria-label="Documento anterior"
                disabled={conArchivo.length < 2} onClick={() => mover(-1)}>←</button>
              <span>{posicion + 1} de {conArchivo.length}</span>
              <button type="button" className="s2-boton secundario" aria-label="Documento siguiente"
                disabled={conArchivo.length < 2} onClick={() => mover(1)}>→</button>
            </div>
          </div>}
          {actual?.url_archivo
            ? (esImagen(actual.archivo_nombre)
                // eslint-disable-next-line @next/next/no-img-element
                ? <img className="s2-visor-imagen" src={actual.url_archivo} alt={actual.nombre} />
                : <iframe className="s2-visor-acuse" title={actual.nombre} src={actual.url_archivo} />)
            : <p className="s2-nota">Elige un documento para verlo aquí.</p>}
        </div>
      </div>
    </section>

    <div className="s2-dictamen-columnas">
      <section className="tarjeta"><h2>Revisión de acreditación legal (por confirmar)</h2>
        {Object.entries(d.contexto.acreditaciones).map(([c, t]) => aplican[c]
          ? <label key={c} className={fila}><input type="checkbox" disabled={bloqueado} checked={!!f[c as keyof Marcas]}
              onChange={(e) => setF({ ...f, [c]: e.target.checked })} /> {t}</label>
          : <div key={c} className="s2-dictamen-automatico"><span>{t}</span><span className="s2-etiqueta">No aplica</span></div>)}
        <h3>Impedimentos</h3>
        <p className="nota">Con cualquier impedimento marcado la solicitud es no procedente. Las dos primeras marcas se precargan del catálogo.</p>
        {Object.entries(d.contexto.impedimentos).map(([c, t]) => (
          <label key={c} className={fila}><input type="checkbox" disabled={bloqueado} checked={!!f[c as keyof Marcas]}
            onChange={(e) => setF({ ...f, [c]: e.target.checked })} /> {t}</label>))}
        <label className={fila}><input type="checkbox" disabled={bloqueado} checked={f.sancion_profepa}
          onChange={(e) => setF({ ...f, sancion_profepa: e.target.checked })} /> La persona tiene una sanción de PROFEPA</label>
        <p className="nota">{d.contexto.aviso_profepa}</p>
        <p>Dictamen técnico previo: <span className="s2-etiqueta s2-exito">{d.contexto.dictamen_tecnico_previo === "procede" ? "Procede" : "Sin dictamen"}</span></p>
      </section>
      <section className="tarjeta"><h2>Resultado</h2>
        <form className="formulario" onSubmit={(e) => e.preventDefault()}>
          <label>Dictamen
            <select disabled={bloqueado || hayImpedimento} value={hayImpedimento ? "no_procedente" : f.resultado}
              onChange={(e) => setF({ ...f, resultado: e.target.value })}>
              <option value="">Selecciona</option><option value="procedente">Procede</option><option value="no_procedente">No procede</option></select></label>
          {!bloqueado && <p className={!hayImpedimento && f.resultado === "procedente" && faltanAcreditaciones.length ? "s2-mensaje error" : "s2-nota"}>
            <strong>Regla:</strong> para «Procede» deben estar marcadas todas las acreditaciones que aplican y ningún impedimento.</p>}
          <p className="s2-nota"><strong>Fundamento legal:</strong> {d.contexto.fundamento_legal}</p>
          <label>{d.contexto.fundamento_manual_activo ? "Fundamento y observaciones" : "Observaciones"}<textarea disabled={bloqueado} rows={6} value={f.motivo} onChange={(e) => setF({ ...f, motivo: e.target.value })} /></label>
          {(corrigeOficio || f.observaciones) && <label>Explica por qué corriges la marca precargada del catálogo
            <textarea disabled={bloqueado} rows={3} value={f.observaciones} onChange={(e) => setF({ ...f, observaciones: e.target.value })} /></label>}
        </form>
        {!bloqueado && <div className="acciones s2-acciones-cierre">
          <button className="s2-boton secundario" onClick={() => llamar("", "PUT", "Borrador guardado.")}>Guardar borrador</button>
          <button className="s2-boton primario" onClick={() => llamar("/emitir", "POST", "Dictamen jurídico emitido.")}>Emitir dictamen</button></div>}
        {emitido && <p className="nota s2-acciones-cierre">Emitido el {new Date(f.emitido_en!).toLocaleString("es-MX")} · Resultado: <strong>{etiqueta(f.resultado)}</strong> · La solicitud quedó {d.estado_solicitud === "factible" ? "factible" : "no procedente"}.</p>}
      </section>
    </div>
    {emitido && <VisorPdf ruta={`/api/juridico/solicitudes/${id}/archivo`} titulo="Dictamen jurídico" nombreDescarga={`dictamen-juridico-${d.folio}.pdf`} alto="50vh" />}
  </div>;
}
export default function PaginaDictamenJuridico() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
