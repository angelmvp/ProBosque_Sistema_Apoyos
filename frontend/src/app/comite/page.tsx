"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { fechaCorta } from "@/compartido/formato";
import { PantallaAccesoDenegado, ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = { id: number; titulo: string; programa: string; estado: string; enviada_en: string | null; acta: string; numero_acuerdo: string };

function Contenido() {
  const [filas, setFilas] = useState<Fila[] | null>(null);
  const [denegado, setDenegado] = useState(false);
  useEffect(() => {
    api.obtener<{ convocatorias: Fila[] }>("/api/comite/convocatorias").then((r) => setFilas(r.convocatorias))
      .catch((e) => { if (e instanceof ErrorApi && e.estado === 403) setDenegado(true); else setFilas([]); });
  }, []);
  if (denegado) return <PantallaAccesoDenegado />;
  if (!filas) return <p>Cargando…</p>;
  return <div className="sprint2-page">
    <p className="eyebrow">HU-15 · Secretaría Técnica del comité</p>
    <h1>Comité</h1>
    <p className="nota">Propuestas enviadas por la Dirección. Los integrantes del comité son registros de demostración ficticios.</p>
    {!filas.length ? <p className="s2-vacio">No hay propuestas enviadas al comité.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Convocatoria</th><th>Enviada</th><th>Acta</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.id}>
          <td>{f.programa}<br /><span className="nota">{f.titulo}</span></td><td>{fechaCorta(f.enviada_en)}</td>
          <td>{f.acta === "emitida" ? <span className="s2-etiqueta s2-exito">Emitida · {f.numero_acuerdo}</span> : f.acta === "borrador" ? "En borrador" : "Sin acta"}</td>
          <td><Link className="s2-enlace" href={`/comite/${f.id}`}>Abrir</Link></td></tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaComite() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
