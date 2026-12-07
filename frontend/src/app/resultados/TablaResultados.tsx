import { fechaCorta } from "@/compartido/formato";
import { FilaResultado } from "./tipos";

const CLASE: Record<string, string> = { aprobada: "s2-exito", lista_espera: "s2-aviso", no_procedente: "s2-neutro", no_aprobada: "s2-neutro" };

/** Tabla pública de un listado: folio, beneficiario (nombre censurado) y resultado (mockup HU-16 / MK-16-2). */
export function TablaResultados({ filas }: { filas: FilaResultado[] }) {
  if (!filas.length) return <p className="s2-vacio">Sin solicitudes en este listado.</p>;
  return <div className="s2-tabla-contenedor"><table className="s2-tabla">
    <thead><tr><th>Folio</th><th>Beneficiario</th><th>Fecha de solicitud</th><th>Resultado</th></tr></thead>
    <tbody>{filas.map((f) => <tr key={`${f.listado}-${f.folio}`}>
      <td>{f.folio}</td><td>{f.nombre}</td><td>{fechaCorta(f.fecha_solicitud)}</td>
      <td><span className={`s2-etiqueta ${CLASE[f.estado] ?? ""}`}>{f.estado_texto}{f.lugar_lista_espera ? ` · lugar ${f.lugar_lista_espera}` : ""}</span></td>
    </tr>)}</tbody></table></div>;
}
