"use client";

import { useEffect, useState } from "react";
import { api } from "@/compartido/api";
import type { Requerimiento } from "@/compartido/tipos";

/** HU-08 · persona solicitante: documentos faltantes, fecha límite y reposición. */
export function PanelFaltantes({ id, alCambiar }: { id: string; alCambiar: () => void }) {
  const [datos, setDatos] = useState<{ estado_solicitud: string; requerimiento: Requerimiento | null } | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [archivos, setArchivos] = useState<Record<string, File | null>>({});
  const [repuestos, setRepuestos] = useState<string[]>([]);

  const cargar = () => api.obtener<typeof datos>(`/api/seguimiento/solicitudes/${id}/requerimiento`)
    .then(setDatos).catch((e) => setMensaje(e.message));
  useEffect(() => { cargar(); }, [id]);

  if (!datos?.requerimiento) return null;
  const req = datos.requerimiento;
  const abierto = datos.estado_solicitud === "con_faltantes" && req.estado === "abierto";

  async function reponer(clave: string) {
    const archivo = archivos[clave];
    if (!archivo) return;
    const form = new FormData(); form.append("requisito", clave); form.append("archivo", archivo);
    try {
      await api.enviarFormulario(`/api/solicitudes/${id}/documentos`, form);
      setRepuestos((previos) => [...previos, clave]); setMensaje("Documento repuesto.");
    } catch (e) { setMensaje((e as Error).message); }
  }
  async function reenviar() {
    try { await api.accion(`/api/seguimiento/solicitudes/${id}/reenviar`); setMensaje("Solicitud reenviada a tu Delegación."); alCambiar(); }
    catch (e) { setMensaje((e as Error).message); }
  }

  return (
    <section className={`s2-mensaje ${req.situacion === "vencido" ? "error" : ""}`} data-prueba="panel-faltantes">
      <h2>Documentos por corregir</h2>
      {abierto ? <p>Fecha límite: <strong>{new Date(req.fecha_limite + "T12:00:00").toLocaleDateString("es-MX")}</strong>
        {" "}({req.dias_restantes} días hábiles restantes de {req.plazo_dias_habiles}).
        {req.situacion === "por_vencer" && " Tu plazo está por vencer."}</p>
        : <p>{req.estado === "vencido" ? "El plazo venció y la solicitud fue desechada." : "Los faltantes ya fueron atendidos."}</p>}
      {req.mensaje && <p>Observación de la Delegación: {req.mensaje}</p>}
      <ul className="s2-lista-faltantes">{req.faltantes.map((item) => (
        <li key={item.clave}>
          <strong>{item.nombre}</strong> — {item.motivo}
          {abierto && <span className="acciones">
            <input type="file" accept=".pdf,.jpg,.jpeg,.png" aria-label={`Archivo para ${item.nombre}`}
              onChange={(e) => setArchivos({ ...archivos, [item.clave]: e.target.files?.[0] ?? null })} />
            <button className="s2-boton secundario" type="button" onClick={() => reponer(item.clave)}>
              {repuestos.includes(item.clave) ? "Reemplazar de nuevo" : "Subir documento"}</button>
          </span>}
        </li>
      ))}</ul>
      {abierto && <button className="s2-boton primario" type="button" onClick={reenviar}>Reenviar solicitud</button>}
      {mensaje && <p role="status">{mensaje}</p>}
    </section>
  );
}
