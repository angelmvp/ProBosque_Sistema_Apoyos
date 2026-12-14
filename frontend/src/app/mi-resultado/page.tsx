"use client";

import Link from "next/link";
import { FormEvent, ReactNode, Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, ErrorApi } from "@/compartido/api";
import { dinero, fechaCorta } from "@/compartido/formato";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { InformeActividades } from "./InformeActividades";

type Resultado = {
  folio: string; solicitud_id: number; programa: string; estado: string; estado_texto: string; siguiente_paso: string; beneficiaria?: boolean;
  resultados_publicados: boolean; hitos: { clave: string; texto: string; alcanzado: boolean }[];
  resultado?: { texto: string; motivo: string; lugar_lista_espera: number | null } | null;
  puntaje?: { total: number; desglose: { criterio?: string; puntos?: number; maximo?: number }[] } | null;
  contrato?: { estado: string; monto_total: string; fecha_limite_firma: string | null; fecha_fin: string | null } | null;
  pagos?: { numero: number; monto: string; condicion: string; estado: string; pago: { fecha: string; medio: string; referencia: string } | null }[];
  cuenta?: { clabe: string; banco: string } | null; sustitucion?: string | null; cierre?: { cerrada_en: string } | null;
};

const EXITO = ["aprobada", "contratada", "verificada", "pagada", "concluida"];
const AVISO = ["lista_espera"];

/** Etiqueta del estado. Antes de publicar los resultados va en gris para no adelantar lo del comité. */
function claseEstado(r: Resultado): string {
  if (!r.resultados_publicados) return "s2-neutro";
  return EXITO.includes(r.estado) ? "s2-exito" : AVISO.includes(r.estado) ? "s2-aviso" : "s2-neutro";
}

function Renglon({ etiqueta, children }: { etiqueta: string; children: ReactNode }) {
  return <div><dt>{etiqueta}</dt><dd>{children}</dd></div>;
}

// Mockup HU28: tarjeta «Folio» con «Consultar» y, debajo, la tarjeta «Resultado» con renglones etiqueta / valor
// (folio, estado y siguiente paso). Lo demás (hitos, puntaje, contrato, pagos) va en los mismos renglones
// (docs/decisiones.md, «HU-19, HU-25, HU-28 y HU-35»).
function Contenido() {
  const parametros = useSearchParams();
  const [folio, setFolio] = useState(parametros.get("folio") ?? "");
  const [r, setR] = useState<Resultado | null>(null);
  const [error, setError] = useState("");
  // HU-20: si aplica el informe de actividades, la página se abre en dos columnas (resultado | informe con visor).
  const [conInforme, setConInforme] = useState(false);
  async function consultar(texto: string) {
    setError(""); setR(null); setConInforme(false);
    try { setR(await api.obtener<Resultado>(`/api/solicitudes/resultado?folio=${encodeURIComponent(texto.trim())}`)); }
    catch (e) { setError(e instanceof ErrorApi ? e.message : "No se pudo consultar."); }
  }
  useEffect(() => { const inicial = parametros.get("folio"); if (inicial) void consultar(inicial); }, [parametros]);
  const enviar = (evento: FormEvent) => { evento.preventDefault(); void consultar(folio); };
  const informe = r?.resultados_publicados && r.contrato?.estado === "firmado";
  return <div className={`sprint2-page${conInforme ? " s2-mi-resultado-dos" : ""}`}>
    <p className="eyebrow">HU-28 · Rol: Solicitante</p>
    <h1>Consulta el resultado de tu solicitud</h1>
    <div className={conInforme ? "s2-mi-resultado-columnas" : ""}>
    <div className="s2-consulta-centrada">
      <form className="s2-tarjeta-consulta" onSubmit={enviar}>
        <label className="s2-etiqueta-campo" htmlFor="folio">Folio</label>
        <div className="s2-folio-consulta">
          <input id="folio" value={folio} onChange={(e) => setFolio(e.target.value)} placeholder="Por ejemplo, CC2026-01" />
          <button className="s2-boton primario" type="submit">Consultar</button>
        </div>
      </form>
      {(r || error) && <section className="s2-tarjeta-consulta" aria-live="polite">
        <strong>Resultado</strong>
        {error ? <p className="s2-error-consulta" role="alert">{error}</p> : r && <>
          <dl className="s2-datos-acuse">
            <Renglon etiqueta="Folio">{r.folio}</Renglon>
            <Renglon etiqueta="Programa">{r.programa}</Renglon>
            <Renglon etiqueta="Estado"><span className={`s2-etiqueta ${claseEstado(r)}`}>{r.estado_texto}</span></Renglon>
            {r.beneficiaria && <Renglon etiqueta="Condición"><span className="s2-etiqueta s2-exito">Persona beneficiaria</span></Renglon>}
            {r.siguiente_paso && <Renglon etiqueta="Siguiente paso">{r.siguiente_paso}</Renglon>}
            {r.resultados_publicados && <>
              {r.resultado && <Renglon etiqueta="Resultado de la convocatoria">{r.resultado.texto}
                {r.resultado.lugar_lista_espera ? ` (lugar ${r.resultado.lugar_lista_espera})` : ""}
                {r.resultado.motivo && <><br /><span className="nota">Motivo: {r.resultado.motivo}</span></>}</Renglon>}
              {r.puntaje && <Renglon etiqueta="Puntaje"><details><summary>{r.puntaje.total} puntos</summary>
                <ul className="s2-lista-derecha">{r.puntaje.desglose.map((d, i) => <li key={i}>{d.criterio}: {d.puntos} de {d.maximo}</li>)}</ul></details></Renglon>}
              {r.contrato && <Renglon etiqueta="Contrato">{r.contrato.estado.replace("_", " ")} · {dinero(r.contrato.monto_total)}
                {r.contrato.estado === "liberado" && ` · firma antes del ${fechaCorta(r.contrato.fecha_limite_firma)}`}
                <br /><Link href={`/solicitudes/${r.solicitud_id}/contrato`}>Ver mi contrato</Link>
                {r.contrato.estado === "firmado" && <> · <Link href={`/solicitudes/${r.solicitud_id}/datos-bancarios`}>Datos bancarios (CLABE)</Link></>}</Renglon>}
              {r.cuenta && <Renglon etiqueta="CLABE">{r.cuenta.clabe} ({r.cuenta.banco})</Renglon>}
              {r.cierre && <Renglon etiqueta="Cierre">Ejercicio cerrado el {fechaCorta(r.cierre.cerrada_en)}</Renglon>}
            </>}
            {r.hitos.length > 0 && <Renglon etiqueta="Avance"><ul className="s2-lista-derecha">{r.hitos.map((h) =>
              <li key={h.clave} className={h.alcanzado ? "" : "nota"}>{h.alcanzado ? "✔" : "○"} {h.texto}</li>)}</ul></Renglon>}
          </dl>
          {r.resultados_publicados && r.sustitucion && <p className="nota">{r.sustitucion}</p>}
          {r.resultados_publicados && !!r.pagos?.length && <div className="s2-tabla-contenedor"><table className="s2-tabla"><thead><tr><th>#</th><th>Monto</th><th>Condición</th><th>Estado</th><th>Pago</th></tr></thead>
            <tbody>{r.pagos.map((p) => <tr key={p.numero}><td>{p.numero}</td><td>{dinero(p.monto)}</td><td>{p.condicion}</td><td>{p.estado}</td>
              <td>{p.pago ? `${p.pago.medio} ${p.pago.referencia} (${fechaCorta(p.pago.fecha)})` : "—"}</td></tr>)}</tbody></table></div>}
        </>}
      </section>}
    </div>
    {informe && r && <InformeActividades key={r.solicitud_id} solicitudId={r.solicitud_id} folio={r.folio} alMostrar={setConInforme} />}
    </div>
  </div>;
}
export default function PaginaMiResultado() {
  return <ProtegidaPorSesion permiso="solicitudes.gestionar_propias"><Suspense fallback={<p>Cargando…</p>}><Contenido /></Suspense></ProtegidaPorSesion>;
}
