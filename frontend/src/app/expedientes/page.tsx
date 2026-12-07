"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

interface Expediente { id: number; folio: string; programa: string; delegacion: string; tramite: string; estado: string }

function Contenido() {
  const { tiene } = useSesion();
  const [expedientes, setExpedientes] = useState<Expediente[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api.obtener<Expediente[]>("/api/expedientes").then(setExpedientes)
      .catch((e) => setError(e instanceof ErrorApi ? e.message : "Error al cargar."));
  }, []);
  return (
    <>
      <h1>{tiene("expedientes.ver_todos") ? "Todos los expedientes" : "Expedientes de mi delegación"}</h1>
      {error && <div className="error">{error}</div>}
      {expedientes?.length === 0 && <div className="aviso">No hay expedientes para mostrar.</div>}
      {!!expedientes?.length && (
        <table><thead><tr><th>Folio</th><th>Programa</th><th>Delegación</th><th>Trámite</th><th>Estado</th><th></th></tr></thead>
          <tbody>{expedientes.map((e) => <tr key={e.id}><td>{e.folio}</td><td>{e.programa}</td><td>{e.delegacion}</td><td>{e.tramite}</td><td>{e.estado}</td>
            <td><Link href={`/expedientes/${e.id}`}>Ver expediente</Link></td></tr>)}</tbody></table>
      )}
    </>
  );
}

export default function PaginaExpedientes() {
  return (
    <ProtegidaPorSesion permisos={["expedientes.ver_todos", "expedientes.ver_delegacion"]}>
      <Contenido />
    </ProtegidaPorSesion>
  );
}
