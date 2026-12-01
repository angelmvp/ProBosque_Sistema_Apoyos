"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Programa = { id: number; clave: string; nombre: string; convocatoria_vigente: boolean };
type Municipio = { id: number; nombre: string };

function Contenido() {
  const router = useRouter();
  const [programas, setProgramas] = useState<Programa[]>([]);
  const [municipios, setMunicipios] = useState<Municipio[]>([]);
  const [programa, setPrograma] = useState("");
  const [municipio, setMunicipio] = useState("");
  const [mensaje, setMensaje] = useState("");
  const [borradorId, setBorradorId] = useState<string | null>(null);

  useEffect(() => {
    const consulta = new URLSearchParams(window.location.search);
    api.obtener<Programa[]>("/api/solicitudes/catalogos/programas").then((lista) => {
      setProgramas(lista);
      const clave = consulta.get("programa");
      const elegido = lista.find((item) => item.clave === clave && item.convocatoria_vigente);
      if (elegido) setPrograma(String(elegido.id));
    }).catch((e) => setMensaje(e.message));
    api.obtener<Municipio[]>("/api/solicitudes/catalogos/municipios").then((lista) => {
      setMunicipios(lista);
      const preseleccion = lista.find((item) => String(item.id) === consulta.get("municipio"));
      if (preseleccion) setMunicipio(String(preseleccion.id));
    }).catch((e) => setMensaje(e.message));
  }, []);

  async function crear(evento: FormEvent) {
    evento.preventDefault();
    setMensaje(""); setBorradorId(null);
    try {
      const solicitud = await api.enviarJson<{ id: number }>("/api/solicitudes", {
        programa_id: Number(programa), municipio_id: Number(municipio),
      });
      router.push(`/solicitudes/${solicitud.id}/paso/1`);
    } catch (e) {
      setMensaje((e as Error).message);
      if (e instanceof ErrorApi) setBorradorId(e.campos.find((c) => c.campo === "borrador_id")?.mensaje ?? null);
    }
  }
  return (
    <div className="sprint2-page solicitud-nueva-page">
      <p className="eyebrow">NUEVA SOLICITUD</p><h1>Iniciar solicitud de apoyo</h1>
      <p className="nota">Selecciona el programa y el municipio del predio. Solo se puede solicitar un programa con convocatoria vigente.</p>
      <form className="formulario solicitud-nueva-formulario" onSubmit={crear}>
        <label>Programa<select required value={programa} onChange={(e) => setPrograma(e.target.value)}>
          <option value="">Selecciona un programa</option>
          {programas.map((item) => <option key={item.id} value={item.id} disabled={!item.convocatoria_vigente}>
            {item.nombre}{item.convocatoria_vigente ? "" : " (sin convocatoria vigente)"}
          </option>)}
        </select></label>
        <label>Municipio<select required value={municipio} onChange={(e) => setMunicipio(e.target.value)}>
          <option value="">Selecciona un municipio</option>{municipios.map((item) => <option key={item.id} value={item.id}>{item.nombre}</option>)}
        </select></label>
        <button className="boton" type="submit">Crear borrador</button>
      </form>
      {mensaje && <p className="s2-mensaje error" role="alert">{mensaje}
        {borradorId && <> <Link href={`/solicitudes/${borradorId}/paso/1`}>Continuar mi borrador</Link></>}</p>}
      <Link href="/solicitudes">Volver a mis solicitudes</Link>
    </div>
  );
}

export default function NuevaSolicitud() {
  return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>;
}
