import { FilaResultado, LISTADOS } from "./tipos";

const CLASE: Record<string, string> = { aprobada: "s2-exito", lista_espera: "s2-aviso", no_procedente: "s2-neutro", no_aprobada: "s2-neutro" };

/** Tabla de resultados como los mockups HU16 y HU16b: una sola lista con Folio, Beneficiario (nombre censurado) y Resultado. */
export function TablaResultados({ filas, listados }: { filas: FilaResultado[]; listados?: string[] }) {
  const orden = LISTADOS.map((l) => l.clave as string).filter((c) => !listados || listados.includes(c));
  const visibles = orden.flatMap((c) => filas.filter((f) => f.listado === c));
  if (!visibles.length) return <p className="s2-vacio">Sin solicitudes en los listados.</p>;
  return <div className="s2-tabla-contenedor"><table className="s2-tabla">
    <thead><tr><th>Folio</th><th>Beneficiario</th><th>Resultado</th></tr></thead>
    <tbody>{visibles.map((f) => <tr key={`${f.listado}-${f.folio}`}>
      <td>{f.folio}</td><td>{f.nombre}</td>
      <td><span className={`s2-etiqueta ${CLASE[f.estado] ?? ""}`}>{f.estado_texto}{f.lugar_lista_espera ? ` · lugar ${f.lugar_lista_espera}` : ""}</span></td>
    </tr>)}</tbody></table></div>;
}
