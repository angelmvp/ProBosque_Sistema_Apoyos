"use client";
import type { ChangeEvent } from "react";

/** Separa los miles con comas sin tocar lo que se va escribiendo en los decimales. */
function conComas(valor: string): string {
  const [entero, decimales] = valor.split(".");
  const miles = entero.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return decimales === undefined ? miles : `${miles}.${decimales}`;
}

/** Deja solo dígitos, un punto y hasta dos decimales. */
function limpiar(texto: string): string {
  const [entero, ...resto] = texto.replace(/[^\d.]/g, "").split(".");
  return resto.length ? `${entero || "0"}.${resto.join("").slice(0, 2)}` : entero;
}

/** Campo de pesos que muestra comas; `valor` y `alCambiar` usan el número sin ellas. */
export function CampoMonto({ valor, alCambiar }: { valor: string; alCambiar: (valor: string) => void }) {
  function cambiar(e: ChangeEvent<HTMLInputElement>) {
    const campo = e.target;
    let antes = campo.value.slice(0, campo.selectionStart ?? campo.value.length).replace(/[^\d.]/g, "").length;
    const limpio = limpiar(campo.value);
    const texto = conComas(limpio);
    // Las comas cambian de lugar: se deja el cursor después del mismo dígito en que estaba.
    let posicion = 0;
    while (antes > 0 && posicion < texto.length) if (texto[posicion++] !== ",") antes--;
    campo.value = texto;
    campo.setSelectionRange(posicion, posicion);
    alCambiar(limpio);
  }
  return <input type="text" inputMode="decimal" value={conComas(valor)} onChange={cambiar} />;
}
