"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { Icono } from "@/compartido/Icono";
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
      {solicitudes.some((item) => item.estado === "baja") &&
        <p className="alerta">Una de tus solicitudes fue dada de baja por incumplimiento. Debes reintegrar a PROBOSQUE el monto del apoyo que hayas recibido; tienes 10 días naturales desde la baja; consulta el monto y la fecha límite en «Mis pagos».</p>}
      {!solicitudes.length && !error && <p className="s2-vacio">Aún no tienes solicitudes. Inicia una nueva para comenzar.</p>}
      {!!solicitudes.length && <div className="s2-tabla-contenedor">
        <table className="s2-tabla">
          <thead><tr><th>Prefolio</th><th>Programa</th><th>Municipio</th><th>Estado</th><th>Fecha de envío</th><th>Folio</th><th>Acciones</th></tr></thead>
          <tbody>{solicitudes.map((solicitud) => (
            <tr key={solicitud.id}>
              <td>{solicitud.prefolio ?? "—"}</td>
              <td>{solicitud.programa}</td>
              <td>{solicitud.municipio}</td>
              <td><span className={`s2-etiqueta ${solicitud.estado === "recibida" ? "s2-exito" : solicitud.estado === "borrador" ? "s2-aviso" : ["con_faltantes", "baja"].includes(solicitud.estado) ? "s2-error" : "s2-neutro"}`}>
                {solicitud.estado.replace("_", " ")}
              </span>
              {solicitud.estado === "baja" && <small style={{ display: "block", marginTop: 4 }}>Devolución del apoyo pendiente</small>}</td>
              <td>{solicitud.enviada_en ? new Date(solicitud.enviada_en).toLocaleDateString("es-MX") : "—"}</td>
              <td>{solicitud.folio ?? "—"}</td>
              <td><div className="acciones-solicitud">
                <Link href={solicitud.estado === "borrador" ? `/solicitudes/${solicitud.id}/paso/1` : `/solicitudes/${solicitud.id}/confirmacion`}>
                  <Icono nombre={solicitud.estado === "borrador" ? "pluma" : "ojo"} />
                  {solicitud.estado === "borrador" ? "Continuar mi borrador" : "Ver"}
                </Link>
                {solicitud.estado === "borrador" &&
                  <button type="button" onClick={() => void descartar(solicitud)}><Icono nombre="basura" />Descartar borrador</button>}
                {solicitud.folio && <Link href={`/mi-resultado?folio=${encodeURIComponent(solicitud.folio)}`}>
                  <Icono nombre="trofeo" />Mi resultado</Link>}
                {solicitud.estado_contrato && <Link href={`/solicitudes/${solicitud.id}/contrato`}>
                  <Icono nombre="pluma" />
                  {solicitud.firma_rechazada ? <strong>Mi contrato (corregir firma)</strong>
                    : solicitud.estado_contrato === "liberado" ? <strong>Mi contrato (firmar)</strong> : "Mi contrato"}</Link>}
                {solicitud.estado_contrato === "firmado" && <>
                  <Link href={`/mis-pagos?solicitud=${solicitud.id}`}><Icono nombre="dinero" />Mis pagos</Link>
                  {["capturando_carbono", "servicios_ambientales_hidrologicos"].includes(solicitud.programa_clave) &&
                    <Link href={`/informe-final?solicitud=${solicitud.id}`}><Icono nombre="portapapeles" />Informe final</Link>}
                  {solicitud.programa_clave === "manejo_forestal_sustentable" &&
                    <Link href={`/entregables?solicitud=${solicitud.id}`}><Icono nombre="portapapeles" />Entregables</Link>}
                </>}
                {solicitud.estado !== "borrador" && <details>
                  <summary><Icono nombre="descarga" />Documentos</summary>
                  <div>
                    {solicitud.acuse_envio_disponible &&
                      <a href={`/api/solicitudes/${solicitud.id}/acuse-envio?descargar=true`}><Icono nombre="hoja" />Acuse de envío</a>}
                    {solicitud.acuse_disponible &&
                      <a href={`/api/solicitudes/${solicitud.id}/acuse?descargar=true`}><Icono nombre="verificado" />Acuse de recepción</a>}
                    <a href={`/api/solicitudes/${solicitud.id}/formatos/fo-pb-501a`}><Icono nombre="hoja" />Solicitud Única (PDF)</a>
                    {solicitud.descarga_word_activa &&
                      <a href={`/api/solicitudes/${solicitud.id}/formatos/fo-pb-501a?formato=docx`}><Icono nombre="hoja" />Solicitud Única (Word)</a>}
                    <a href={`/api/solicitudes/${solicitud.id}/formatos/fo-pb-502`}><Icono nombre="hoja" />Registro de Información (PDF)</a>
                    {solicitud.descarga_word_activa &&
                      <a href={`/api/solicitudes/${solicitud.id}/formatos/fo-pb-502?formato=docx`}><Icono nombre="hoja" />Registro de Información (Word)</a>}
                  </div>
                </details>}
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
