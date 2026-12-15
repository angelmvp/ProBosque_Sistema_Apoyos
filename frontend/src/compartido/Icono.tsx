/** Iconos de línea propios (24 × 24); toman el color del texto. Son decorativos: el rótulo va siempre al lado. */
const TRAZOS = {
  descarga: "M12 3v12M7 11l5 5 5-5M4 20h16",
  basura: "M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14M10 11v6M14 11v6",
  campana: "M6 17V11a6 6 0 0 1 12 0v6l2 2H4l2-2ZM10 22h4",
  persona: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8ZM4 21a8 8 0 0 1 16 0",
  megafono: "M3 10v4h4l8 5V5l-8 5H3ZM18 9a4 4 0 0 1 0 6M7 14l1 6h3",
  lupa: "M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14ZM20 20l-4-4",
  mas: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 8v8M8 12h8",
  hoja: "M6 3h9l4 4v14H6V3ZM14 3v5h5M9 12h7M9 16h7",
  carpeta: "M3 6h6l2 2h10v11H3V6Z",
  bandeja: "M4 13l3-9h10l3 9v7H4v-7ZM4 13h5l1 3h4l1-3h5",
  reloj: "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18ZM12 7v5l4 2",
  ubicacion: "M12 21s-7-6-7-11a7 7 0 0 1 14 0c0 5-7 11-7 11ZM12 12a2 2 0 1 0 0-4 2 2 0 0 0 0 4Z",
  poligono: "M5 7l9-3 6 9-7 7-9-5 1-8ZM5 7h.01M14 4h.01M20 13h.01M13 20h.01M4 15h.01",
  portapapeles: "M9 4h6v3H9V4ZM9 5H6v16h12V5h-3M9 14l2 2 4-4",
  balanza: "M12 4v17M7 21h10M5 7h14M5 7l-3 7h6L5 7ZM19 7l-3 7h6l-3-7Z",
  orden: "M10 6h11M10 12h11M10 18h11M3 6h2M3 12h2M3 18h2",
  grupo: "M9 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM3 20a6 6 0 0 1 12 0M16 5a3 3 0 0 1 0 6M17 14a5 5 0 0 1 4 6",
  trofeo: "M8 4h8v6a4 4 0 0 1-8 0V4ZM8 6H4a4 4 0 0 0 4 5M16 6h4a4 4 0 0 1-4 5M12 14v4M8 21h8M9 18h6",
  pluma: "M4 20l1-5L16 4l4 4L9 19l-5 1ZM14 6l4 4",
  calculadora: "M5 3h14v18H5V3ZM8 7h8M8 12h.01M12 12h.01M16 12h.01M8 17h.01M12 17h.01M16 17h.01",
  dinero: "M3 6h18v12H3V6ZM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6ZM6 9h.01M18 15h.01",
  verificado: "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6l8-3ZM8.500 12l2.500 2.500 4.500-5",
  alerta: "M12 3L2 20h20L12 3ZM12 10v4M12 17h.01",
  cambio: "M4 8h15l-4-4M20 16H5l4 4",
  candado: "M6 11h12v10H6V11ZM8 11V8a4 4 0 0 1 8 0v3M12 15v2",
  ojo: "M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7ZM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
  casa: "M3 11l9-8 9 8M5 10v11h5v-6h4v6h5V10",
  arbol: "M12 3l6 8h-3l4 6H5l4-6H6l6-8ZM12 17v4",
  salir: "M10 4H4v16h6M9 12h11M16 8l4 4-4 4",
  entrar: "M14 4h6v16h-6M3 12h11M10 8l4 4-4 4",
} as const;

export type NombreIcono = keyof typeof TRAZOS;

export function Icono({ nombre }: { nombre: NombreIcono }) {
  return (
    <svg className="icono" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">
      <path d={TRAZOS[nombre]} />
    </svg>
  );
}
