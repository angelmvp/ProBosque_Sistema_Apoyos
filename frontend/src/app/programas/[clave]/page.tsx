"use client";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { useSesion } from "@/modulos/acceso/ContextoSesion";
import { ETIQUETA_ESTADO, fechaCorta } from "@/compartido/formato";
import type { DetallePrograma } from "@/compartido/tipos";
import { ListaArchivosPublicacion } from "@/modulos/convocatorias/ListaArchivosPublicacion";

/** HU-02: detalle de un programa con visor de convocatoria y documentos etiquetados. */
export default function PaginaPrograma() {
  const { clave } = useParams<{ clave: string }>();
  const municipio = useSearchParams().get("municipio");
  const { sesion, tiene } = useSesion();
  const [d, setD] = useState<DetallePrograma | null>(null);
  const [error, setError] = useState("");
  const [resultados, setResultados] = useState<number[]>([]);

  useEffect(() => {
    api.obtener<DetallePrograma>(`/api/publico/programas/${clave}${municipio ? `?municipio_id=${municipio}` : ""}`)
      .then(setD).catch((e: Error) => setError(e.message));
  }, [clave, municipio]);
  useEffect(() => {
    api.obtener<{ convocatorias: { id: number }[] }>("/api/publico/resultados")
      .then((r) => setResultados(r.convocatorias.map((c) => c.id))).catch(() => setResultados([]));
  }, []);

  if (error) return <div className="error">{error}</div>;
  if (!d) return <p>Cargando…</p>;
  const pub = d.publicacion;
  const conResultados = [pub?.id, d.ultima_publicada?.id].find((x) => x != null && resultados.includes(x));

  return (
    <>
      <p><Link href="/">← Volver a convocatorias</Link></p>
      <h1>{d.nombre}</h1>
      <span className={`etiqueta ${d.estado}`}>{ETIQUETA_ESTADO[d.estado]}</span>
      {d.convocatoria_abierta && (!sesion || tiene("solicitudes.gestionar_propias")) && (
        <p>
          <Link className="boton" href={sesion
            ? `/solicitudes/nueva?programa=${d.clave}${municipio ? `&municipio=${municipio}` : ""}`
            : `/ingresar?siguiente=${encodeURIComponent(`/solicitudes/nueva?programa=${d.clave}`)}`}>
            Aplicar a esta convocatoria
          </Link>
          {!sesion && <span className="nota"> Necesitas ingresar como persona solicitante.</span>}
        </p>
      )}
      {conResultados != null && (
        <p>
          <Link className="boton azul" href={`/resultados?convocatoria=${conResultados}`}>Ver resultados publicados</Link>
          <span className="nota"> Ya se publicaron los resultados de esta convocatoria.</span>
        </p>
      )}
      <div className="dos-columnas">
        <section>
          {pub?.url_visor ? (
            <>
              <h2>{pub.titulo}</h2>
              <p className="nota">Vigencia: {fechaCorta(pub.vigencia_inicio)} al {fechaCorta(pub.vigencia_fin)} · <a href={pub.url_visor} target="_blank" rel="noreferrer">Abrir PDF en otra pestaña</a></p>
              {d.estado === "historica" && <div className="aviso">Esta convocatoria ya concluyó. Se muestra solo como consulta.</div>}
              <iframe className="visor" src={pub.url_visor} title={`Convocatoria: ${pub.titulo}`} />
            </>
          ) : (
            pub?.archivos.length ? (
              <>
                <h2>{pub.titulo}</h2>
                {d.estado === "historica" && <div className="aviso">Esta convocatoria ya concluyó. Se muestra solo como consulta.</div>}
              </>
            ) : <div className="aviso">Por ahora no hay una convocatoria abierta para este programa.</div>
          )}
          {pub?.archivos.length ? (
            <section>
              <h2>Documentos de la convocatoria</h2>
              <ListaArchivosPublicacion archivos={pub.archivos} />
            </section>
          ) : null}
        </section>
        <aside>
          <div className="tarjeta">
            <h2>Delegación que te atiende</h2>
            {d.delegacion ? (
              <>
                <strong>{d.delegacion.nombre}</strong>
                {d.municipio && <span className="nota">Municipio: {d.municipio.nombre}</span>}
                <span>Domicilio: {d.delegacion.domicilio ?? "por confirmar"}</span>
                <span>Teléfono: {d.delegacion.telefono ?? "por confirmar"}</span>
                <span>Horario: {d.delegacion.horario ?? "por confirmar"}</span>
              </>
            ) : (
              <span className="nota">Elige un municipio en el portal para ver tu delegación.</span>
            )}
          </div>
          <div className="tarjeta" style={{ marginTop: "1rem" }}>
            <h2>Formatos descargables</h2>
            {d.formatos.length ? d.formatos.map((f) => <a key={f.clave} href={f.url}>{f.nombre}</a>) : <span className="nota">Sin formatos asociados.</span>}
          </div>
        </aside>
      </div>
    </>
  );
}
