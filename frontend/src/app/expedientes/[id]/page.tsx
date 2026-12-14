"use client";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { fechaCorta, ETIQUETA_ESTADO } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

interface Documento { id: number; origen: string; tipo: string; etiqueta: string; nombre_original: string; url: string; etapa: number }
interface Etapa { numero: number; nombre: string; estado: "completada" | "actual" | "detenida" | "pendiente" }
interface Detalle {
  id: number; folio: string; prefolio: string | null; tramite: string; programa: string; delegacion: string;
  estado: string; solicitante: string; municipio: string; creado_en: string; solicitud_id: number | null;
  convocatoria: { id: number; titulo: string; vigencia_inicio: string; vigencia_fin: string; estado: string } | null;
  documentos: Documento[]; persona_id: number | null;
  paso_actual: number | null; situacion: string; etapas: Etapa[];
}

const ETAPA_ETIQUETA: Record<Etapa["estado"], [string, string]> = {
  completada: ["Completada", "s2-exito"], actual: ["En curso", "s2-aviso"],
  detenida: ["Detenida aquí", "s2-error"], pendiente: ["Pendiente", "s2-neutro"],
};

function Contenido() {
  const { id } = useParams<{ id: string }>();
  // `?volver=/comite/1` o `/poligonos/1`: se abrió desde la aprobación del comité (HU-15) o la validación del polígono.
  const volver = useSearchParams().get("volver");
  const hayRegreso = volver?.startsWith("/") ?? false;
  const [d, setD] = useState<Detalle | null>(null);
  const [error, setError] = useState("");
  const [visto, setVisto] = useState<Documento | null>(null);
  const [vista, setVista] = useState<"pasos" | "lista">("pasos");
  // «Ver expediente completo»: abre de una vez las minutas y los anexos.
  const [completo, setCompleto] = useState(false);
  // Los demás folios de la misma persona en este programa (refrendo): es un solo expediente visto por convocatoria.
  const [hermanos, setHermanos] = useState<{ id: number; folio: string }[]>([]);
  useEffect(() => {
    api.obtener<Detalle>(`/api/expedientes/${id}`)
      .then((r) => {
        setD(r); setVisto([...r.documentos].sort((a, b) => a.etapa - b.etapa)[0] ?? null);
        if (r.persona_id === null) return;
        api.obtener<{ id: number; folio: string; programa: string; persona_id: number | null }[]>("/api/expedientes")
          .then((l) => setHermanos(l.filter((x) => x.persona_id === r.persona_id && x.programa === r.programa)
            .sort((a, b) => a.id - b.id)))
          .catch(() => setHermanos([]));
      })
      .catch((e) => setError(e instanceof ErrorApi ? e.message : "Error al cargar."));
  }, [id]);
  if (error) return <div className="error">{error}</div>;
  if (!d) return <p>Cargando…</p>;
  const presentados = d.documentos.filter((x) => x.origen === "presentado");
  const generados = d.documentos.filter((x) => x.origen === "generado");
  const imagen = visto && /\.(png|jpe?g)$/i.test(visto.nombre_original);
  const porPasos = vista === "pasos" && d.etapas.length > 0;
  const actual = d.etapas.find((x) => x.numero === d.paso_actual);
  const boton = (x: Documento) =>
    <button key={x.id} type="button" className="s2-enlace" aria-current={visto?.id === x.id}
      style={{ textAlign: "left", fontWeight: visto?.id === x.id ? 700 : 400 }} onClick={() => setVisto(x)}>{x.etiqueta}</button>;
  // Los documentos principales quedan a la vista; minutas y anexos, plegados.
  const grupo = (documentos: Documento[]) => {
    const extra = (x: Documento) => x.tipo.startsWith("minuta_") || x.tipo.startsWith("evidencia_");
    const plegados = documentos.filter(extra);
    return <>
      {documentos.filter((x) => !extra(x)).map(boton)}
      {plegados.length > 0 && <details key={String(completo)} open={completo} className="s2-plegable">
        <summary>Minutas y anexos ({plegados.length})</summary>
        <div className="s2-plegados">{plegados.map(boton)}</div>
      </details>}
    </>;
  };
  return (
    <>
      <p>{hayRegreso ? <Link href={volver!}>{volver!.startsWith("/poligonos") ? "← Validación del polígono" : "← Aprobación de solicitudes"}</Link> : <Link href="/expedientes">← Expedientes</Link>}</p>
      <h1>Expediente {d.folio}</h1>
      <p className="nota">Solo lectura · {d.programa} · {d.delegacion}</p>
      {hermanos.length > 1 && <p>Solicitudes de esta persona en el programa:{" "}
        {hermanos.map((x) => x.id === d.id ? <strong key={x.id}>{x.folio} </strong>
          : <span key={x.id}><Link href={`/expedientes/${x.id}`}>{x.folio}</Link>{" "}</span>)}</p>}
      {actual && <p>Estado actual: <span className={`s2-etiqueta ${ETAPA_ETIQUETA[actual.estado][1]}`}>
        Paso {actual.numero} de {d.etapas.length} · {actual.nombre}</span> {d.situacion}</p>}
      <div className="dos-columnas">
        <section>
          <div className="tarjeta">
            <h2>Datos del expediente</h2>
            <span>Folio: <strong>{d.folio}</strong>{d.prefolio && <> (prefolio {d.prefolio})</>}</span>
            <span>Persona solicitante: {d.solicitante || "—"}</span>
            <span>Municipio: {d.municipio || "—"}</span>
            <span>Trámite: {d.tramite}</span>
            {d.convocatoria && <span>Convocatoria: {d.convocatoria.titulo} ({fechaCorta(d.convocatoria.vigencia_inicio)} al {fechaCorta(d.convocatoria.vigencia_fin)}) ·
              estado actual: {ETIQUETA_ESTADO[d.convocatoria.estado] ?? d.convocatoria.estado}</span>}
          </div>
          <div className="tarjeta" style={{ marginTop: "1rem" }}>
            {d.etapas.length > 0 && <div className="acciones" role="group" aria-label="Forma de ver los documentos">
              <button type="button" className={`s2-boton compacto ${porPasos ? "primario" : "secundario"}`} aria-pressed={porPasos}
                onClick={() => setVista("pasos")}>Por pasos</button>
              <button type="button" className={`s2-boton compacto ${porPasos ? "secundario" : "primario"}`} aria-pressed={!porPasos}
                onClick={() => setVista("lista")}>Lista de archivos</button>
            </div>}
            <button type="button" className="s2-boton compacto secundario" aria-pressed={completo}
              style={{ alignSelf: "flex-start" }}
              onClick={() => setCompleto(!completo)}>{completo ? "Ocultar minutas y anexos" : "Ver expediente completo"}</button>
            {porPasos ? <ol className="s2-linea-vida">{d.etapas.map((etapa) => {
              const suyos = d.documentos.filter((x) => x.etapa === etapa.numero);
              const [texto, clase] = ETAPA_ETIQUETA[etapa.estado];
              return <li key={etapa.numero} className={etapa.estado}>
                <span className="s2-numero">{etapa.numero}</span>
                <div>
                  <p><strong>{etapa.nombre}</strong> <span className={`s2-etiqueta ${clase}`}>{texto}</span></p>
                  {grupo(suyos)}
                  {!suyos.length && etapa.estado !== "pendiente" && <span className="nota">Sin documentos en este paso.</span>}
                </div>
              </li>;
            })}</ol> : <>
              <h2>Documentos presentados</h2>
              {presentados.length ? grupo(presentados) : <span className="nota">Sin documentos presentados.</span>}
              <h2>Documentos generados</h2>
              {generados.length ? grupo(generados)
                : <span className="nota">Aún no hay documentos generados (dictámenes y oficios llegan en sprints siguientes).</span>}
            </>}
          </div>
        </section>
        <aside>
          {visto ? <div className="tarjeta">
            <h2>{visto.etiqueta}</h2>
            {imagen
              // eslint-disable-next-line @next/next/no-img-element
              ? <img className="s2-visor-imagen" src={visto.url} alt={visto.etiqueta} />
              : <iframe className="s2-visor-acuse" title={visto.etiqueta} src={visto.url} />}
            <a href={`${visto.url}?descargar=true`}>Descargar</a>
          </div> : <p className="nota">Este expediente aún no tiene documentos.</p>}
        </aside>
      </div>
    </>
  );
}

export default function DetalleExpediente() {
  return (
    <ProtegidaPorSesion permisos={["expedientes.ver_todos", "expedientes.ver_delegacion"]}>
      <Suspense fallback={<p>Cargando…</p>}><Contenido /></Suspense>
    </ProtegidaPorSesion>
  );
}
