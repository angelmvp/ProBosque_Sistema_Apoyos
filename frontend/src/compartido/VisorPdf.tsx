"use client";

import { useState, type ReactNode } from "react";

/** Visor incrustado de un PDF o imagen con enlaces para abrirlo en otra pestaña y descargarlo.
 *  `ruta` debe servir el archivo en línea; con `?descargar=true` lo sirve como descarga. */
export function VisorPdf({ ruta, titulo, nombreDescarga, alto = "70vh", extra, recargar = true }:
  { ruta: string; titulo: string; nombreDescarga: string; alto?: string; extra?: ReactNode; recargar?: boolean }) {
  const separador = ruta.includes("?") ? "&" : "?";
  // Falla intermitente al abrir documentos (2026-12-13): si el navegador deja en blanco el PDF incrustado, «Recargar»
  // vuelve a montar el visor con una petición nueva, sin salir de la pantalla.
  const [intento, setIntento] = useState(0);
  return (
    <div className="s2-visor">
      <iframe key={intento} className="s2-visor-acuse" title={titulo} src={ruta} style={{ minHeight: alto }} />
      <div className="acciones">
        <a className="s2-boton secundario" href={ruta} target="_blank" rel="noreferrer">Ver en otra pestaña</a>
        <a className="s2-boton primario" href={ruta.startsWith("blob:") ? ruta : `${ruta}${separador}descargar=true`}
          download={nombreDescarga}>Descargar (PDF)</a>
        {recargar && <button type="button" className="s2-boton secundario" onClick={() => setIntento((n) => n + 1)}>Recargar visor</button>}
        {extra}
      </div>
    </div>
  );
}
