"use client";

import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { ElegirSolicitud } from "@/compartido/ElegirSolicitud";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Pagos = {
  pagos?: { numero: number; monto: string; condicion: string; estado: string; pago: { fecha: string; medio: string; referencia: string } | null }[];
  cuenta?: { clabe: string; banco: string } | null;
};

/** Pagos de la persona beneficiaria: antes iban dentro de «Mi resultado» y el equipo no los encontraba. */
function PagosDe({ solicitudId, folio }: { solicitudId: number; folio: string }) {
  const [datos, setDatos] = useState<Pagos | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api.obtener<Pagos>(`/api/solicitudes/resultado?folio=${encodeURIComponent(folio)}`).then(setDatos)
      .catch((e) => setError(e instanceof ErrorApi ? e.message : "No se pudo consultar."));
  }, [folio]);
  if (error) return <p className="alerta">{error}</p>;
  if (!datos) return <p>Cargando…</p>;
  return <section className="s2-tarjeta-consulta">
    <strong>Folio {folio}</strong>
    <dl className="s2-datos-acuse"><div><dt>CLABE</dt>
      <dd>{datos.cuenta ? `${datos.cuenta.clabe} (${datos.cuenta.banco})` : "Sin registrar"}
        <br /><Link href={`/solicitudes/${solicitudId}/datos-bancarios`}>Datos bancarios (CLABE)</Link></dd></div></dl>
    {datos.pagos?.length ? <div className="s2-tabla-contenedor"><table className="s2-tabla">
      <thead><tr><th>#</th><th>Monto</th><th>Condición</th><th>Estado</th><th>Pago</th></tr></thead>
      <tbody>{datos.pagos.map((p) => <tr key={p.numero}><td>{p.numero}</td><td>{dinero(p.monto)}</td><td>{p.condicion}</td><td>{p.estado}</td>
        <td>{p.pago ? `${p.pago.medio} ${p.pago.referencia} (${fechaCorta(p.pago.fecha)})` : "—"}</td></tr>)}</tbody>
    </table></div> : <p className="nota">Todavía no hay pagos programados.</p>}
  </section>;
}

export default function PaginaMisPagos() {
  return <ProtegidaPorSesion permiso="solicitudes.gestionar_propias"><div className="sprint2-page">
    <p className="eyebrow">HU-28 · Rol: Beneficiario</p>
    <h1>Mis pagos</h1>
    <Suspense fallback={<p>Cargando…</p>}>
      <ElegirSolicitud aplica={(s) => s.estado_contrato === "firmado" && !!s.folio}
        vacio="Tus pagos aparecen aquí cuando tienes un contrato firmado.">
        {(s) => <PagosDe key={s.id} solicitudId={s.id} folio={s.folio!} />}
      </ElegirSolicitud>
    </Suspense>
  </div></ProtegidaPorSesion>;
}
