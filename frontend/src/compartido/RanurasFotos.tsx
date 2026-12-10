"use client";

import { ChangeEvent, useEffect, useRef, useState } from "react";

/** Una foto en una ranura: un archivo elegido en el navegador (aún sin subir) o uno ya guardado en el servidor (`src`). */
export type FotoRanura = { clave: string | number; nombre: string; archivo?: File; src?: string };

/** Imagen de la ranura. Si el archivo no es una imagen (p. ej. un PDF de una evidencia anterior), muestra su nombre. */
function Vista({ foto }: { foto: FotoRanura }) {
  const [url, setUrl] = useState(foto.src ?? "");
  const [falla, setFalla] = useState(false);
  useEffect(() => {
    if (!foto.archivo) return;
    const u = URL.createObjectURL(foto.archivo); setUrl(u);
    return () => URL.revokeObjectURL(u);
  }, [foto.archivo]);
  if (falla) return <span className="s2-foto-nombre">{foto.nombre}</span>;
  return url ? <img src={url} alt={foto.nombre} onError={() => setFalla(true)} /> : null;
}

/** Evidencia fotográfica en ranuras «Foto 1», «Foto 2», «Foto 3» con «+ Agregar», como el mockup HU20 (pedido del equipo:
 *  se usa también en la visita técnica, HU-09, y en los incumplimientos, HU-25). Cada foto se ve en miniatura y se quita con ×.
 *  `aceptar` permite otros tipos (HU-25 acepta PDF; la ranura muestra su nombre). `alAgregar` recibe a lo más las fotos que caben; `alQuitar` se omite para dejarla de solo lectura. */
export function RanurasFotos({ fotos, maximo, alAgregar, alQuitar, enlazar = false, aceptar = "image/jpeg,image/png", rotulo = "Foto" }: {
  fotos: FotoRanura[]; maximo: number; alAgregar?: (archivos: File[], sobrantes: number) => void;
  alQuitar?: (indice: number) => void; enlazar?: boolean; aceptar?: string; rotulo?: string;
}) {
  const entrada = useRef<HTMLInputElement>(null);
  function elegir(evento: ChangeEvent<HTMLInputElement>) {
    const elegidas = Array.from(evento.target.files ?? []);
    evento.target.value = ""; // para poder volver a elegir la misma foto después de quitarla
    const lugar = maximo - fotos.length;
    alAgregar?.(elegidas.slice(0, lugar), Math.max(0, elegidas.length - lugar));
  }
  return <div className="s2-fotos-informe">
    {Array.from({ length: maximo }, (_, i) => {
      const foto = fotos[i];
      if (!foto) return alAgregar ? <div key={`vacia-${i}`} className="s2-foto-ranura">{rotulo} {i + 1}</div> : null;
      const vista = <Vista foto={foto} />;
      return <div key={foto.clave} className="s2-foto-ranura" title={foto.nombre}>
        {enlazar && foto.src ? <a href={foto.src} target="_blank" rel="noreferrer">{vista}</a> : vista}
        {alQuitar && <button type="button" className="s2-foto-quitar" aria-label={`Quitar ${rotulo.toLowerCase()} ${i + 1}`} onClick={() => alQuitar(i)}>×</button>}
      </div>;
    })}
    {alAgregar && <>
      <button type="button" className="s2-foto-ranura s2-foto-agregar" disabled={fotos.length >= maximo}
        onClick={() => entrada.current?.click()}>+ Agregar</button>
      <input ref={entrada} type="file" accept={aceptar} multiple hidden onChange={elegir} />
    </>}
  </div>;
}
