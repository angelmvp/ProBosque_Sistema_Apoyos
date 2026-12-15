"use client";

import { Suspense } from "react";
import { ElegirSolicitud } from "@/compartido/ElegirSolicitud";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { InformeActividades } from "./InformeActividades";

export default function PaginaInformeFinal() {
  return <ProtegidaPorSesion permiso="solicitudes.gestionar_propias"><div className="sprint2-page s2-informe-pagina">
    <h1>Informe de actividades</h1>
    <Suspense fallback={<p>Cargando…</p>}>
      <ElegirSolicitud aplica={(s) => ["capturando_carbono", "servicios_ambientales_hidrologicos"].includes(s.programa_clave) && s.estado_contrato === "firmado"}
        vacio="El informe de actividades se entrega cuando tienes un contrato firmado de Capturando Carbono o de Servicios Ambientales Hidrológicos.">
        {(s) => <InformeActividades key={s.id} solicitudId={s.id} folio={s.folio ?? ""} />}
      </ElegirSolicitud>
    </Suspense>
  </div></ProtegidaPorSesion>;
}
