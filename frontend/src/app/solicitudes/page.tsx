"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/compartido/api";
import type { Solicitud } from "@/compartido/tipos";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

function Contenido() {
  const [solicitudes, setSolicitudes] = useState<Solicitud[]>([]);
  const [error, setError] = useState("");
  const cargar = useCallback(() => {
    api.obtener<Solicitud[]>("/api/solicitudes").then(setSolicitudes).catch((e) => setError(e.message));
  }, []);
  useEffect(() => { cargar(); }, [cargar]);

  async function descartar(solicitud: Solicitud) {
    if (!window.confirm(`¿Descartar el borrador ${solicitud.prefolio ?? solicitud.id}? Se borrarán sus datos y documentos.`)) return;
    try {
      await api.accion(`/api/solicitudes/${solicitud.id}`, "DELETE");
      cargar();
    } catch (e) { setError((e as Error).message); }
  }

  const hayBorrador = solicitudes.some((item) => item.estado === "borrador");
  return (
    <div className="sprint2-page solicitudes-page">
      <div className="encabezado-pagina">
        <div><p className="eyebrow">SOLICITUDES DE APOYO</p><h1>Mis solicitudes</h1></div>
        {!hayBorrador && <Link className="boton" href="/solicitudes/nueva">Nueva solicitud</Link>}
      </div>
      {hayBorrador && <p className="nota">Solo puedes tener un borrador a la vez: continúalo o descártalo para iniciar otra solicitud.</p>}
      {error && <p className="alerta">{error}</p>}
      {!solicitudes.length && !error && <p className="s2-vacio">Aún no tienes solicitudes. Inicia una nueva para comenzar.</p>}
      {!!solicitudes.length && <div className="s2-tabla-contenedor">
        <table className="s2-tabla">
          <thead><tr><th>Prefolio</th><th>Programa</th><th>Municipio</th><th>Estado</th><th>Fecha de envío</th><th>Folio</th><th>Acciones</th></tr></thead>
          <tbody>{solicitudes.map((solicitud) => (
            <tr key={solicitud.id}>
              <td>{solicitud.prefolio ?? "—"}</td>
              <td>{solicitud.programa}</td>
              <td>{solicitud.municipio}</td>
              <td><span className={`s2-etiqueta ${solicitud.estado === "recibida" ? "s2-exito" : solicitud.estado === "borrador" ? "s2-aviso" : solicitud.estado === "con_faltantes" ? "s2-error" : "s2-neutro"}`}>
                {solicitud.estado.replace("_", " ")}
              </span></td>
              <td>{solicitud.enviada_en ? new Date(solicitud.enviada_en).toLocaleDateString("es-MX") : "—"}</td>
              <td>{solicitud.folio ?? "—"}</td>
              <td><div className="acciones">
                <Link href={solicitud.estado === "borrador" ? `/solicitudes/${solicitud.id}/paso/1` : `/solicitudes/${solicitud.id}/confirmacion`}>
                  {solicitud.estado === "borrador" ? "Continuar mi borrador" : "Ver"}
                </Link>
                {solicitud.estado === "borrador" &&
                  <button className="s2-enlace" type="button" onClick={() => void descartar(solicitud)}>Descartar borrador</button>}
                {solicitud.folio && <Link href={`/mi-resultado?folio=${encodeURIComponent(solicitud.folio)}`}>Mi resultado</Link>}
                {solicitud.estado_contrato && <Link href={`/solicitudes/${solicitud.id}/contrato`}>
                  {solicitud.firma_rechazada ? <strong>Mi contrato (corregir firma)</strong>
                    : solicitud.estado_contrato === "liberado" ? <strong>Mi contrato (firmar)</strong> : "Mi contrato"}</Link>}
                {solicitud.acuse_envio_disponible &&
                  <a href={`/api/solicitudes/${solicitud.id}/acuse-envio?descargar=true`}>Acuse de envío</a>}
                {solicitud.acuse_disponible &&
                  <a href={`/api/solicitudes/${solicitud.id}/acuse?descargar=true`}>Acuse de recepción</a>}
                {solicitud.estado !== "borrador" && <>
                  <a href={`/api/solicitudes/${solicitud.id}/formatos/fo-pb-501a`}>Solicitud Única (Word)</a>
                  <a href={`/api/solicitudes/${solicitud.id}/formatos/fo-pb-502`}>Registro de Información (Word)</a>
                </>}
              </div></td>
            </tr>
          ))}</tbody>
        </table>
      </div>}
    </div>
  );
}

export default function PaginaSolicitudes() {
  return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>;
}
