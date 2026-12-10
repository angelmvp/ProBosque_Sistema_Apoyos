"use client";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { fechaCorta, ETIQUETA_ESTADO } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

interface Documento { id: number; origen: string; tipo: string; etiqueta: string; nombre_original: string; url: string }
interface Detalle {
  id: number; folio: string; prefolio: string | null; tramite: string; programa: string; delegacion: string;
  estado: string; solicitante: string; municipio: string; creado_en: string; solicitud_id: number | null;
  convocatoria: { id: number; titulo: string; vigencia_inicio: string; vigencia_fin: string; estado: string } | null;
  documentos: Documento[];
}

function Contenido() {
  const { id } = useParams<{ id: string }>();
  // `?volver=/comite/1`: se abrió desde la aprobación del comité (HU-15).
  const volver = useSearchParams().get("volver");
  const desdeComite = volver?.startsWith("/") ?? false;
  const [d, setD] = useState<Detalle | null>(null);
  const [error, setError] = useState("");
  const [visto, setVisto] = useState<Documento | null>(null);
  useEffect(() => {
    api.obtener<Detalle>(`/api/expedientes/${id}`).then((r) => { setD(r); setVisto(r.documentos[0] ?? null); })
      .catch((e) => setError(e instanceof ErrorApi ? e.message : "Error al cargar."));
  }, [id]);
  if (error) return <div className="error">{error}</div>;
  if (!d) return <p>Cargando…</p>;
  const presentados = d.documentos.filter((x) => x.origen === "presentado");
  const generados = d.documentos.filter((x) => x.origen === "generado");
  const imagen = visto && /\.(png|jpe?g)$/i.test(visto.nombre_original);
  return (
    <>
      <p>{desdeComite ? <Link href={volver!}>← Aprobación de solicitudes</Link> : <Link href="/expedientes">← Expedientes</Link>}</p>
      <h1>Expediente {d.folio}</h1>
      <p className="nota">Solo lectura · {d.programa} · {d.delegacion} · estado: {d.estado}</p>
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
            <h2>Documentos presentados</h2>
            {presentados.length ? presentados.map((x) => <button key={x.id} type="button" className="s2-enlace" onClick={() => setVisto(x)}>{x.etiqueta}</button>)
              : <span className="nota">Sin documentos presentados.</span>}
            <h2>Documentos generados</h2>
            {generados.length ? generados.map((x) => <button key={x.id} type="button" className="s2-enlace" onClick={() => setVisto(x)}>{x.etiqueta}</button>)
              : <span className="nota">Aún no hay documentos generados (dictámenes y oficios llegan en sprints siguientes).</span>}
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
