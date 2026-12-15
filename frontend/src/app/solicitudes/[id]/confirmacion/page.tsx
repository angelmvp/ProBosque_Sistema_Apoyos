"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import type { Solicitud } from "@/compartido/tipos";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";
import { PanelFaltantes } from "./PanelFaltantes";

const ETIQUETA_ESTADO: Record<string, string> = {
  con_faltantes: "Con documentos faltantes", desechada: "Desechada por vencer el plazo",
  no_procedente: "No procedente", dictaminada: "Dictaminada", factible: "Factible",
  aprobada: "Aprobada", lista_espera: "En lista de espera", no_aprobada: "No aprobada",
  contratada: "Contratada", baja: "Baja", verificada: "Verificada", posible_incumplimiento: "Posible incumplimiento",
  pagada: "Pagada", concluida: "Concluida", suspendida: "Suspendida",
};

function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [solicitud, setSolicitud] = useState<Solicitud | null>(null);
  const [error, setError] = useState("");

  const cargar = () => api.obtener<Solicitud>(`/api/solicitudes/${id}`).then(setSolicitud).catch((e) => setError(e.message));
  useEffect(() => { cargar(); }, [id]);

  if (!solicitud) return <div className="sprint2-page"><p>{error || "Cargando acuse…"}</p></div>;
  const recibida = solicitud.estado === "recibida";
  return (
    <div className="sprint2-page s2-confirmacion">
      <p className="eyebrow">HU-06 · HU-07 · Rol: persona solicitante</p>
      <div className="s2-acuse-columnas">
      <article className="s2-tarjeta-acuse">
        <span className="s2-etiqueta s2-exito">Solicitud enviada</span>
        <h1>{recibida ? (solicitud.acuse_disponible ? "Acuse de recepción" : "Solicitud recibida") : "Acuse de envío"}</h1>
        <p className="nota">Prefolio</p>
        <strong className="s2-folio">{solicitud.prefolio ?? "—"}</strong>
        <p className="nota">Folio definitivo</p>
        <strong className="s2-folio" data-prueba="folio">
          {solicitud.folio ?? "Se asignará cuando la Delegación reciba tu solicitud"}
        </strong>
        <dl className="s2-datos-acuse">
          <div><dt>Programa</dt><dd>{solicitud.programa}</dd></div>
          <div><dt>Solicitante</dt><dd>{solicitud.nombre_solicitante}</dd></div>
          <div><dt>Fecha de envío</dt><dd>{solicitud.enviada_en ? new Date(solicitud.enviada_en).toLocaleString("es-MX") : "—"}</dd></div>
          <div><dt>Estado del trámite</dt><dd>{recibida ? "Recibida por la Delegación" : ETIQUETA_ESTADO[solicitud.estado] ?? "En revisión documental"}</dd></div>
        </dl>
        {["con_faltantes", "desechada", "no_procedente"].includes(solicitud.estado) &&
          <PanelFaltantes id={id} alCambiar={cargar} />}
        <h2>Mi solicitud llena</h2>
        <p className="nota">Los formatos oficiales con los datos que capturaste.</p>
        {[["fo-pb-501a", "Solicitud Única (FO-PB-501-A)"], ["fo-pb-502", "Registro de Información (FO-PB-502)"]]
          .map(([clave, nombre]) => (
            <div className="s2-formato" key={clave}>
              <a className="s2-boton secundario" href={`/api/solicitudes/${id}/formatos/${clave}?formato=pdf`}>
                Descargar {nombre} en PDF</a>
              {solicitud.descarga_word_activa &&
                <a href={`/api/solicitudes/${id}/formatos/${clave}?formato=docx`}>en Word</a>}
            </div>
          ))}
        <div className="acciones">
          {["aprobada", "contratada", "verificada", "pagada", "concluida", "baja"].includes(solicitud.estado) &&
            <Link className="s2-boton primario" href={`/solicitudes/${id}/contrato`}>Mi contrato</Link>}
          <Link className="s2-boton secundario" href="/solicitudes">Mis solicitudes</Link>
        </div>
      </article>
      <section className="s2-tarjeta-acuse s2-acuse-documentos">
        {recibida && solicitud.acuse_disponible && <>
          <h2>Acuse de recepción (folio {solicitud.folio})</h2>
          <VisorPdf ruta={`/api/solicitudes/${id}/acuse`} titulo="Acuse de recepción"
            nombreDescarga={`acuse-recepcion-${solicitud.folio}.pdf`} alto="70vh" />
        </>}
        {solicitud.acuse_envio_disponible && <>
          <h2>Acuse de envío (prefolio {solicitud.prefolio})</h2>
          <VisorPdf ruta={`/api/solicitudes/${id}/acuse-envio`} titulo="Acuse de envío"
            nombreDescarga={`acuse-envio-${solicitud.prefolio}.pdf`} alto={recibida ? "40vh" : "70vh"} />
        </>}
      </section>
      </div>
    </div>
  );
}

export default function ConfirmacionSolicitud() {
  return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>;
}
