"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { api } from "@/compartido/api";
import type { Solicitud } from "@/compartido/tipos";

/** Lista las solicitudes propias que cumplen `aplica` y muestra una: la de `?solicitud=`, la elegida o la primera.
 *  Así «Mis pagos» e «Informe final» se abren desde el menú sin saber el folio. */
export function ElegirSolicitud({ aplica, vacio, children }:
  { aplica: (s: Solicitud) => boolean; vacio: string; children: (s: Solicitud) => ReactNode }) {
  const pedida = Number(useSearchParams().get("solicitud"));
  const [lista, setLista] = useState<Solicitud[] | null>(null);
  const [elegida, setElegida] = useState(0);
  const [error, setError] = useState("");
  useEffect(() => {
    api.obtener<Solicitud[]>("/api/solicitudes").then((r) => setLista(r.filter(aplica))).catch((e) => setError(e.message));
  }, []);
  if (error) return <p className="alerta">{error}</p>;
  if (!lista) return <p>Cargando…</p>;
  const actual = lista.find((s) => s.id === (elegida || pedida)) ?? lista[0];
  if (!actual) return <p className="s2-vacio">{vacio} <Link href="/solicitudes">Ver mis solicitudes</Link></p>;
  return <>
    {lista.length > 1 && <label className="s2-campo s2-elegir-solicitud">Solicitud
      <select value={actual.id} onChange={(e) => setElegida(Number(e.target.value))}>
        {lista.map((s) => <option key={s.id} value={s.id}>{s.folio ?? s.prefolio} · {s.programa}</option>)}
      </select></label>}
    {children(actual)}
  </>;
}
