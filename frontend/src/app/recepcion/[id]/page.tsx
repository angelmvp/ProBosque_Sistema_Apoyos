"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { api } from "@/compartido/api";
import type { RequisitoSolicitud } from "@/compartido/tipos";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { VisorPdf } from "@/compartido/VisorPdf";

type RecepcionDetalle = {
  id: number; prefolio: string | null; programa: string; municipio: string; delegacion: string;
  estado: string; folio: string | null; enviada_en: string | null;
  nombre_solicitante: string; correo_solicitante: string;
  datos_501: Record<string, unknown>; datos_502: Record<string, unknown>;
  documentos: RequisitoSolicitud[];
  acuse_disponible: boolean; acuse_envio_disponible: boolean; acuse_recepcion_activo: boolean;
  descarga_word_activa: boolean;
  puede_generar_folio: boolean; pendientes_revision: string[];
  revision: { observacion: string };
};

const ETIQUETAS: Record<string, string> = {
  tipo_persona: "Tipo de persona", tipo_persona_otro: "Otro tipo de persona", denominacion: "Denominación o razón social",
  predio_nombre: "Nombre del predio", poblacion_localidad: "Población o localidad", pmf_vigente: "Predio con PMF vigente",
  cuenta_certificado: "Cuenta con certificado", tipo_certificado: "Tipo de certificado",
  superficie_total: "Superficie total (ha)", otro_programa_beneficiado: "Beneficiado por otro programa",
  otro_programa_detalle: "Otro programa (detalle)", mantenimiento_navidena_anio: "Año de plantación navideña",
  declaratoria_no_litigio: "Declaratoria de no litigio", grupos: "Grupos", refrendo: "Refrendo o mantenimiento",
  primer_apellido: "Primer apellido", segundo_apellido: "Segundo apellido", nombres: "Nombre(s)",
  fecha_nacimiento: "Fecha de nacimiento", sexo: "Sexo", estado_civil: "Estado civil",
  grado_estudios: "Grado de estudios", tipo_identificacion: "Identificación", folio_identificacion: "Folio de identificación",
  nacionalidad: "Nacionalidad", entidad_nacimiento: "Entidad de nacimiento", curp: "CURP",
  telefono_fijo: "Teléfono fijo", telefono_celular: "Teléfono celular", correo_electronico: "Correo electrónico",
  cuenta_red_social: "Red social", calle: "Calle", numero_exterior: "Número exterior", numero_interior: "Número interior",
  colonia: "Colonia", entre_calle: "Entre calle", y_calle: "Y calle", otra_referencia: "Otra referencia",
  localidad: "Localidad", municipio: "Municipio", entidad: "Entidad", codigo_postal: "Código postal",
  lugar_fecha: "Lugar y fecha de elaboración", nombre_beneficiario: "Persona solicitante y/o beneficiaria",
  solicitante: "Persona solicitante / Presidente(a)", secretario: "Secretario(a)", tesorero: "Tesorero(a)",
  segunda_beneficiaria: "Segunda persona beneficiaria",
};
const OCULTOS = new Set(["fecha_elaboracion", "lugar_elaboracion"]);

function mostrar(valor: unknown): string {
  if (valor === null || valor === undefined || valor === "") return "—";
  if (typeof valor === "boolean") return valor ? "Sí" : "No";
  if (valor === "si") return "Sí";
  if (valor === "no") return "No";
  if (Array.isArray(valor)) return valor.map((item) => mostrar(item)).join(", ");
  if (typeof valor === "object") {
    return Object.entries(valor as Record<string, unknown>).filter(([, item]) => item !== "")
      .map(([clave, item]) => `${ETIQUETAS[clave] ?? clave.replaceAll("_", " ")}: ${mostrar(item)}`).join(" · ");
  }
  return String(valor);
}

function esImagen(nombre: string | null | undefined) {
  return /\.(png|jpe?g)$/i.test(nombre ?? "");
}

function Contenido() {
  const { id } = useParams<{ id: string }>();
  // `?lectura=1&volver=/comite/1`: consulta del comité en solo lectura (sin ✓/✗ ni recepción).
  const parametros = useSearchParams();
  const soloLectura = parametros.has("lectura");
  const volver = parametros.get("volver")?.startsWith("/") ? parametros.get("volver")! : null;
  const [solicitud, setSolicitud] = useState<RecepcionDetalle | null>(null);
  const [observacion, setObservacion] = useState("");
  const [motivos, setMotivos] = useState<Record<string, string>>({});
  const [rechazando, setRechazando] = useState<string | null>(null);
  const [visto, setVisto] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [error, setError] = useState(false);
  const [procesando, setProcesando] = useState(false);
  // Aviso de la sección «Recepción», abajo, junto al botón que lo produjo.
  const [avisoRecepcion, setAvisoRecepcion] = useState<{ error: boolean; texto: string } | null>(null);

  const cargar = useCallback(async () => {
    const detalle = await api.obtener<RecepcionDetalle>(`/api/recepcion/solicitudes/${id}`);
    setSolicitud(detalle);
    setObservacion(detalle.revision.observacion);
    setMotivos(Object.fromEntries(detalle.documentos.map((d) => [d.clave, d.observacion])));
    setVisto((actual) => actual ?? detalle.documentos.find((d) => d.url_archivo)?.clave ?? null);
  }, [id]);

  useEffect(() => { cargar().catch((e: Error) => { setMensaje(e.message); setError(true); }); }, [cargar]);

  async function revisar(clave: string, resultado: "cumple" | "no_cumple") {
    setMensaje(""); setError(false);
    try {
      const detalle = await api.enviarJson<RecepcionDetalle>(
        `/api/recepcion/solicitudes/${id}/documentos/${clave}/revision`,
        { resultado, observacion: resultado === "no_cumple" ? (motivos[clave] ?? "") : "" }, "PUT");
      setSolicitud(detalle);
      setRechazando(null);
    } catch (e) { setMensaje((e as Error).message); setError(true); }
  }

  async function procesar(generar: boolean) {
    setProcesando(true); setAvisoRecepcion(null);
    try {
      await api.enviarJson(`/api/recepcion/solicitudes/${id}/recibir`, { observacion });
      await cargar();
      setAvisoRecepcion({ error: false, texto: generar
        ? (solicitud?.acuse_recepcion_activo ? "Recepción registrada: folio y acuse generados." : "Recepción registrada: folio generado.")
        : "Se registraron los documentos faltantes." });
    } catch (e) { setAvisoRecepcion({ error: true, texto: (e as Error).message }); }
    finally { setProcesando(false); }
  }

  if (!solicitud) return <div className="sprint2-page"><p>{mensaje || "Cargando expediente…"}</p></div>;
  const recibida = solicitud.estado === "recibida";
  const documentos = solicitud.documentos.filter((d) => d.aplica && d.clave !== "registro_502");
  const actual = documentos.find((d) => d.clave === visto) ?? null;
  // Visor: se recorren solo los documentos que la persona subió, en el orden del FO-PB-501-A.
  const conArchivo = documentos.filter((d) => d.url_archivo);
  const posicion = conArchivo.findIndex((d) => d.clave === visto);
  const mover = (paso: number) => {
    if (!conArchivo.length) return;
    const siguiente = (posicion + paso + conArchivo.length) % conArchivo.length;
    setVisto(conArchivo[siguiente].clave);
  };

  return (
    <div className="sprint2-page recepcion-detalle-page">
      {soloLectura
        ? <Link href={volver ?? "/comite"}>← Aprobación de solicitudes</Link>
        : <Link href="/recepcion">← Solicitudes por recibir</Link>}
      <p className="eyebrow">{soloLectura ? "HU-15 · Consulta de la solicitud (solo lectura)" : "HU-07 · MK-07-2 · Delegación Regional Forestal"}</p>
      <h1>{soloLectura ? `Solicitud ${solicitud.folio ?? solicitud.prefolio ?? solicitud.id}` : `Revisión de la solicitud ${solicitud.prefolio ?? solicitud.id}`}</h1>
      <p className="nota">
        {solicitud.programa} · {solicitud.municipio} · {solicitud.estado.replace("_", " ")}
        {solicitud.folio && <> · Folio <strong>{solicitud.folio}</strong></>}
      </p>
      {mensaje && <p className={`s2-mensaje${error ? " error" : ""}`} role="status">{mensaje}</p>}

      <div className="s2-recepcion-columnas">
        <div className="s2-recepcion-izquierda">
          <Seccion titulo="Datos de la persona solicitante">
            <p><strong>{solicitud.nombre_solicitante}</strong><br />{solicitud.correo_solicitante}</p>
            <p>Enviada: {solicitud.enviada_en ? new Date(solicitud.enviada_en).toLocaleString("es-MX") : "—"}</p>
          </Seccion>
          <Seccion titulo="Solicitud Única (FO-PB-501)"><ListaDatos datos={solicitud.datos_501} /></Seccion>
          <Seccion titulo="Registro de Información (FO-PB-502)"><ListaDatos datos={solicitud.datos_502} /></Seccion>
          <Seccion titulo="Solicitud llena">
            <p className="s2-nota">Los formatos oficiales con los datos que capturó la persona solicitante.</p>
            {[["fo-pb-501a", "Solicitud Única (FO-PB-501-A)"], ["fo-pb-502", "Registro de Información (FO-PB-502)"]]
              .map(([clave, nombre]) => (
                <div className="s2-formato" key={clave}>
                  <a className="s2-boton secundario" href={`/api/recepcion/solicitudes/${id}/formatos/${clave}?formato=pdf`}>
                    Descargar {nombre} en PDF</a>
                  {solicitud.descarga_word_activa &&
                    <a href={`/api/recepcion/solicitudes/${id}/formatos/${clave}?formato=docx`}>en Word</a>}
                </div>
              ))}
          </Seccion>
        </div>

        <div className="s2-recepcion-derecha">
          <Seccion titulo="Documentos presentados">
            {documentos.map((documento) => {
              const resultado = documento.resultado;
              return (
                <div className={`s2-documento-revision${visto === documento.clave ? " activo" : ""}`} key={documento.clave}>
                  <div>
                    <strong>{documento.numero ? `${documento.numero}. ` : ""}{documento.nombre}</strong>
                    <p>{documento.archivo_nombre ?? "Sin archivo"}</p>
                    {documento.url_archivo && <button type="button" className="s2-enlace"
                      onClick={() => setVisto(documento.clave)}>Ver en el visor</button>}
                    {!documento.archivo_id && <span className="s2-etiqueta s2-error">Falta documento</span>}
                    {resultado === "cumple" && <span className="s2-etiqueta s2-exito">✓ Cumple</span>}
                    {resultado === "no_cumple" && <span className="s2-etiqueta s2-error">✗ No cumple</span>}
                    {resultado === "no_cumple" && documento.observacion && <p className="s2-motivo">{documento.observacion}</p>}
                  </div>
                  {!recibida && !soloLectura && documento.archivo_id && (
                    <div className="s2-incidencia">
                      <div className="acciones">
                        {/* Mientras se captura el ✗, solo «No cumple» queda marcado. */}
                        <button type="button" className={`s2-boton ${resultado === "cumple" && rechazando !== documento.clave ? "primario" : "secundario"}`}
                          onClick={() => void revisar(documento.clave, "cumple")}>✓ Cumple</button>
                        <button type="button" className={`s2-boton ${resultado === "no_cumple" || rechazando === documento.clave ? "primario" : "secundario"}`}
                          onClick={() => setRechazando(documento.clave)}>✗ No cumple</button>
                      </div>
                      {rechazando === documento.clave && <>
                        <label className="s2-campo"><span>Observación (obligatoria)</span>
                          <textarea value={motivos[documento.clave] ?? ""}
                            onChange={(e) => setMotivos((m) => ({ ...m, [documento.clave]: e.target.value }))}
                            placeholder="Ej. El documento no es legible" /></label>
                        <button type="button" className="s2-boton secundario"
                          onClick={() => void revisar(documento.clave, "no_cumple")}>Guardar ✗</button>
                      </>}
                    </div>
                  )}
                </div>
              );
            })}
          </Seccion>

          <Seccion titulo="Visor del documento">
            {conArchivo.length > 0 && <div className="s2-visor-navegacion">
              <strong>{actual ? `${actual.numero ? `${actual.numero}. ` : ""}${actual.nombre}` : "—"}</strong>
              <div className="acciones">
                <button type="button" className="s2-boton secundario" aria-label="Documento anterior"
                  disabled={conArchivo.length < 2} onClick={() => mover(-1)}>←</button>
                <span>{posicion + 1} de {conArchivo.length}</span>
                <button type="button" className="s2-boton secundario" aria-label="Documento siguiente"
                  disabled={conArchivo.length < 2} onClick={() => mover(1)}>→</button>
              </div>
            </div>}
            {actual?.url_archivo
              ? (esImagen(actual.archivo_nombre)
                  // eslint-disable-next-line @next/next/no-img-element
                  ? <img className="s2-visor-imagen" src={actual.url_archivo} alt={actual.nombre} />
                  : <iframe className="s2-visor-acuse" title={actual.nombre} src={actual.url_archivo} />)
              : <p className="s2-nota">Elige un documento para verlo aquí.</p>}
          </Seccion>

          {!soloLectura && <Seccion titulo="Recepción">
            {!recibida && <>
            <label className="s2-campo"><span>Observaciones generales (opcional)</span>
              <textarea value={observacion} onChange={(e) => setObservacion(e.target.value)} /></label>
            <div className="acciones">
              {solicitud.puede_generar_folio
                ? <button className="s2-boton primario" type="button" disabled={procesando}
                    onClick={() => void procesar(true)}>
                    {solicitud.acuse_recepcion_activo ? "Generar folio y acuse" : "Generar folio"}</button>
                : <button className="s2-boton primario" type="button" disabled={procesando}
                    onClick={() => void procesar(false)}>Registrar documentos faltantes</button>}
            </div>
            {!solicitud.puede_generar_folio && <p className="s2-nota">
              El folio solo se genera cuando todos los documentos obligatorios están en ✓ Cumple.
              Pendientes: {solicitud.pendientes_revision.length}.</p>}
            </>}
            {recibida && !avisoRecepcion && <p className="s2-nota">
              Solicitud recibida con el folio <strong>{solicitud.folio}</strong>.</p>}
            {avisoRecepcion && <p className={`s2-mensaje${avisoRecepcion.error ? " error" : ""}`} role="status">
              {avisoRecepcion.texto}{recibida && !avisoRecepcion.error && <> Folio <strong>{solicitud.folio}</strong>.</>}</p>}
            {(recibida || (avisoRecepcion && !avisoRecepcion.error)) && <div className="acciones">
              <Link className="s2-boton secundario" href="/recepcion">Regresar a solicitudes</Link>
            </div>}
          </Seccion>}

          {recibida && solicitud.acuse_disponible && <Seccion titulo={`Acuse de recepción · folio ${solicitud.folio}`}>
            <VisorPdf ruta={`/api/recepcion/solicitudes/${id}/acuse/archivo`} titulo="Acuse de recepción"
              nombreDescarga={`acuse-recepcion-${solicitud.folio}.pdf`} alto="50vh" />
          </Seccion>}
          {solicitud.acuse_envio_disponible && <Seccion titulo="Acuse de envío (prefolio)">
            <a className="s2-boton secundario" href={`/api/recepcion/solicitudes/${id}/acuse-envio/archivo`}
              target="_blank" rel="noreferrer">Ver acuse de envío</a>
          </Seccion>}
        </div>
      </div>
    </div>
  );
}

function Seccion({ titulo, children }: { titulo: string; children: React.ReactNode }) {
  return <section className="s2-seccion"><h2>{titulo}</h2><div className="s2-seccion-contenido">{children}</div></section>;
}

function ListaDatos({ datos }: { datos: Record<string, unknown> }) {
  return <dl className="s2-lista-datos">
    {Object.entries(datos).filter(([clave, valor]) => !OCULTOS.has(clave) && valor !== "" && valor !== null && valor !== false)
      .map(([clave, valor]) => (
        <div key={clave}><dt>{ETIQUETAS[clave] ?? clave.replaceAll("_", " ")}</dt><dd>{mostrar(valor)}</dd></div>
      ))}
  </dl>;
}

export default function RevisionRecepcionPage() {
  return <ProtegidaPorSesion><Suspense fallback={<p>Cargando…</p>}><Contenido /></Suspense></ProtegidaPorSesion>;
}
