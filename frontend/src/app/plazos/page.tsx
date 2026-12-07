"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Fila = {
  solicitud_id: number; prefolio: string | null; folio: string | null; programa: string; solicitante: string;
  situacion: "en_plazo" | "por_vencer" | "vencido" | "cumplido"; dias_restantes: number; fecha_limite: string;
  estado_solicitud: string;
};
const ETIQUETAS = { en_plazo: "En plazo", por_vencer: "Por vencer", vencido: "Vencido", cumplido: "Atendido" };
const CLASES = { en_plazo: "s2-exito", por_vencer: "s2-aviso", vencido: "s2-error", cumplido: "s2-exito" };

function Contenido() {
  const [filas, setFilas] = useState<Fila[]>([]);
  const [mensaje, setMensaje] = useState("");
  const cargar = () => api.obtener<Fila[]>("/api/seguimiento/plazos").then(setFilas).catch((e) => setMensaje(e.message));
  useEffect(() => { cargar(); }, []);
  async function procesar() {
    try {
      const r = await api.accion<{ desechadas: unknown[] }>("/api/seguimiento/vencimientos");
      setMensaje(`${r.desechadas.length} solicitud(es) desechada(s) por plazo vencido.`); cargar();
    } catch (e) { setMensaje((e as Error).message); }
  }
  return <div className="sprint2-page">
    <p className="eyebrow">HU-08 · Rol: Delegación Regional Forestal</p>
    <h1>Seguimiento de plazos</h1>
    <p className="nota">Solicitudes con documentos faltantes. Los días son hábiles; el plazo vencido desecha la solicitud.</p>
    {mensaje && <p className="s2-mensaje" role="status">{mensaje}</p>}
    <div className="acciones"><button className="s2-boton secundario" onClick={procesar}>Procesar vencimientos</button></div>
    {!filas.length ? <p className="s2-vacio">No hay solicitudes con faltantes.</p> :
      <div className="s2-tabla-contenedor"><table className="s2-tabla">
        <thead><tr><th>Folio / prefolio</th><th>Solicitante</th><th>Programa</th><th>Fecha límite</th><th>Días restantes</th><th>Estado</th><th></th></tr></thead>
        <tbody>{filas.map((f) => <tr key={`${f.solicitud_id}-${f.fecha_limite}`}>
          <td>{f.folio ?? f.prefolio}</td><td>{f.solicitante}</td><td>{f.programa}</td>
          <td>{new Date(f.fecha_limite + "T12:00:00").toLocaleDateString("es-MX")}</td>
          <td>{f.dias_restantes} días</td>
          <td><span className={`s2-etiqueta ${CLASES[f.situacion]}`}>{ETIQUETAS[f.situacion]}</span></td>
          <td><Link className="s2-enlace" href={`/recepcion/${f.solicitud_id}`}>Abrir</Link></td>
        </tr>)}</tbody></table></div>}
  </div>;
}
export default function PaginaPlazos() { return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>; }
