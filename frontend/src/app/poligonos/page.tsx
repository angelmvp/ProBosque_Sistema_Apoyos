"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

type Fila = { solicitud_id: number; folio: string; programa: string; municipio: string;
  superficie_declarada_ha: number | null;
  // validacion (HU-10.5): null si la validación de la Delegación está desactivada.
  poligono: { superficie_calculada_ha: number; elegible: boolean; validacion: Validacion | null } | null };
type Validacion = "pendiente" | "validado" | "devuelto";

const ETIQUETA_VALIDACION: Record<Validacion, [string, string]> = {
  pendiente: ["Por validar", "s2-aviso"], validado: ["Validado", "s2-exito"], devuelto: ["Devuelto al técnico", "s2-error"],
};

function Contenido() {
  const { tiene } = useSesion();
  const valida = tiene("poligonos.validar") && !tiene("poligonos.capturar");
  const [filas, setFilas] = useState<Fila[]>([]);
  const [mensaje, setMensaje] = useState("");
  useEffect(() => { api.obtener<Fila[]>("/api/poligonos/pendientes").then(setFilas).catch((e) => setMensaje(e.message)); }, []);
  return <div className="sprint2-page">
    <p className="eyebrow">{valida ? "HU-10.5 · Validación de polígonos" : "HU-10 · Polígonos de predios"}</p>
    <h1>Polígonos georreferenciados</h1>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    {!filas.length ? <p className="s2-vacio">No hay solicitudes con folio.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio</th><th>Programa</th><th>Municipio</th><th>Declarada (ha)</th><th>Polígono</th>
          {filas.some((f) => f.poligono?.validacion) && <th>Validación de la Delegación</th>}<th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={f.solicitud_id}>
          <td>{f.folio}</td><td>{f.programa}</td><td>{f.municipio}</td><td>{f.superficie_declarada_ha ?? "—"}</td>
          <td>{f.poligono ? <span className={`s2-etiqueta ${f.poligono.elegible ? "s2-exito" : "s2-error"}`}>
            {f.poligono.superficie_calculada_ha.toFixed(4)} ha · {f.poligono.elegible ? "elegible" : "no elegible"}</span> : "Sin capturar"}</td>
          {filas.some((x) => x.poligono?.validacion) && <td>{f.poligono?.validacion && f.poligono.elegible
            ? <span className={`s2-etiqueta ${ETIQUETA_VALIDACION[f.poligono.validacion][1]}`}>{ETIQUETA_VALIDACION[f.poligono.validacion][0]}</span> : "—"}</td>}
          <td><Link className="s2-enlace" href={`/poligonos/${f.solicitud_id}`}>
            {valida && f.poligono?.validacion === "pendiente" && f.poligono.elegible ? "Validar" : "Abrir"}</Link></td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaPoligonos() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
