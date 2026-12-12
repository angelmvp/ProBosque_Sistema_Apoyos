"use client";

import type { ReactNode } from "react";

/** Visor incrustado de un PDF o imagen con enlaces para abrirlo en otra pestaña y descargarlo.
 *  `ruta` debe servir el archivo en línea; con `?descargar=true` lo sirve como descarga. */
export function VisorPdf({ ruta, titulo, nombreDescarga, alto = "70vh", extra }:
  { ruta: string; titulo: string; nombreDescarga: string; alto?: string; extra?: ReactNode }) {
  const separador = ruta.includes("?") ? "&" : "?";
  return (
    <div className="s2-visor">
      <iframe className="s2-visor-acuse" title={titulo} src={ruta} style={{ minHeight: alto }} />
      <div className="acciones">
        <a className="s2-boton secundario" href={ruta} target="_blank" rel="noreferrer">Ver en otra pestaña</a>
        <a className="s2-boton primario" href={`${ruta}${separador}descargar=true`}
          download={nombreDescarga}>Descargar (PDF)</a>
        {extra}
      </div>
    </div>
  );
}
