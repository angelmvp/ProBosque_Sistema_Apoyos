"use client";

import Link from "next/link";
import { FormEvent, Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, ErrorApi } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { InformeActividades } from "./InformeActividades";

type Resultado = {
  folio: string; solicitud_id: number; programa: string; estado: string; estado_texto: string; siguiente_paso: string;
  resultados_publicados: boolean; hitos: { clave: string; texto: string; alcanzado: boolean }[];
  resultado?: { texto: string; motivo: string; lugar_lista_espera: number | null } | null;
  puntaje?: { total: number; desglose: { criterio?: string; puntos?: number; maximo?: number }[] } | null;
  contrato?: { estado: string; monto_total: string; fecha_limite_firma: string | null; fecha_fin: string | null } | null;
  pagos?: { numero: number; monto: string; condicion: string; estado: string; pago: { fecha: string; medio: string; referencia: string } | null }[];
  cuenta?: { clabe: string; banco: string } | null; sustitucion?: string | null; cierre?: { cerrada_en: string } | null;
};

// Mockup HU-28: folio con «Consultar» y, debajo, el resultado (folio, estado, siguiente paso) o el error.
function Contenido() {
  const parametros = useSearchParams();
  const [folio, setFolio] = useState(parametros.get("folio") ?? "");
  const [r, setR] = useState<Resultado | null>(null);
  const [error, setError] = useState("");
  async function consultar(texto: string) {
    setError(""); setR(null);
    try { setR(await api.obtener<Resultado>(`/api/solicitudes/resultado?folio=${encodeURIComponent(texto.trim())}`)); }
    catch (e) { setError(e instanceof ErrorApi ? e.message : "No se pudo consultar."); }
  }
  useEffect(() => { const inicial = parametros.get("folio"); if (inicial) void consultar(inicial); }, [parametros]);
  const enviar = (evento: FormEvent) => { evento.preventDefault(); void consultar(folio); };
  return <div className="sprint2-page">
    <p className="eyebrow">HU-28 · Persona solicitante</p>
    <h1>Consulta el resultado de tu solicitud</h1>
    <form className="tarjeta formulario" onSubmit={enviar}>
      <label className="s2-campo" htmlFor="folio">Folio</label>
      <div className="acciones"><input id="folio" value={folio} onChange={(e) => setFolio(e.target.value)} placeholder="Por ejemplo, CC2026-01" />
        <button className="s2-boton primario" type="submit">Consultar</button></div>
    </form>
    {error && <p className="s2-mensaje error" role="alert">{error}</p>}
    {r && <section className="tarjeta" aria-live="polite"><h2>Resultado</h2>
      <p><strong>Folio:</strong> {r.folio} · {r.programa}</p>
      <p><strong>Estado:</strong> <span className="s2-etiqueta s2-neutro">{r.estado_texto}</span></p>
      <p><strong>Siguiente paso:</strong> {r.siguiente_paso}</p>
      <p><strong>Avance:</strong> {r.hitos.map((h) => `${h.alcanzado ? "✔" : "○"} ${h.texto}`).join("  ")}</p>
      {r.resultados_publicados && <>
        {r.resultado && <p><strong>Resultado de la convocatoria:</strong> {r.resultado.texto}
          {r.resultado.lugar_lista_espera ? ` (lugar ${r.resultado.lugar_lista_espera})` : ""}{r.resultado.motivo && ` · Motivo: ${r.resultado.motivo}`}</p>}
        {r.puntaje && <details><summary>Puntaje: {r.puntaje.total} puntos</summary>
          <ul>{r.puntaje.desglose.map((d, i) => <li key={i}>{d.criterio}: {d.puntos} de {d.maximo}</li>)}</ul></details>}
        {r.sustitucion && <p className="nota">{r.sustitucion}</p>}
        {r.contrato && <p><strong>Contrato:</strong> {r.contrato.estado.replace("_", " ")} · {dinero(r.contrato.monto_total)}
          {r.contrato.estado === "liberado" && ` · firma antes del ${fechaCorta(r.contrato.fecha_limite_firma)}`}
          {" "}<Link href={`/solicitudes/${r.solicitud_id}/contrato`}>Ver mi contrato</Link></p>}
        {r.cuenta && <p><strong>CLABE:</strong> {r.cuenta.clabe} ({r.cuenta.banco})</p>}
        {!!r.pagos?.length && <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>#</th><th>Monto</th><th>Condición</th><th>Estado</th><th>Pago</th></tr></thead>
          <tbody>{r.pagos.map((p) => <tr key={p.numero}><td>{p.numero}</td><td>{dinero(p.monto)}</td><td>{p.condicion}</td><td>{p.estado}</td>
            <td>{p.pago ? `${p.pago.medio} ${p.pago.referencia} (${fechaCorta(p.pago.fecha)})` : "—"}</td></tr>)}</tbody></table></div>}
        {r.cierre && <p className="nota">El ejercicio de la convocatoria se cerró el {fechaCorta(r.cierre.cerrada_en)}.</p>}
        {r.contrato?.estado === "firmado" && <p><Link href={`/solicitudes/${r.solicitud_id}/datos-bancarios`}>Datos bancarios (CLABE)</Link></p>}
      </>}
    </section>}
    {r?.resultados_publicados && r.contrato?.estado === "firmado" && <InformeActividades key={r.solicitud_id} solicitudId={r.solicitud_id} folio={r.folio} />}
  </div>;
}
export default function PaginaMiResultado() {
  return <ProtegidaPorSesion permiso="solicitudes.gestionar_propias"><Suspense fallback={<p>Cargando…</p>}><Contenido /></Suspense></ProtegidaPorSesion>;
}
