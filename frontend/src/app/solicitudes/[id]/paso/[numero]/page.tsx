"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState, type ChangeEvent, type FormEvent, type ReactNode } from "react";
import { api, ErrorApi } from "@/compartido/api";
import type { RequisitoSolicitud, Solicitud } from "@/compartido/tipos";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import {
  desdeClaveElector, desdeCurp, ENTIDADES, ESTADOS_CIVILES, EXTRANJERO, GRADOS_ESTUDIO, PAISES,
  TIPOS_IDENTIFICACION, type CodigoPostal,
} from "@/compartido/catalogos";

type Persona = { nombre: string; primer_apellido: string; segundo_apellido: string };
type FilaRefrendo = { anio: string; folio: string };
type Refrendo = { aplica: string; folios: FilaRefrendo[] };
type Datos501 = {
  refrendo: Refrendo;
  tipo_persona: string; tipo_persona_otro: string; denominacion: string;
  personas: { solicitante: Persona; secretario: Persona; tesorero: Persona; segunda_beneficiaria: Persona };
  grupos: string[]; predio_nombre: string; predio_codigo_postal: string; poblacion_localidad: string;
  pmf_vigente: string; cuenta_certificado: string; tipo_certificado: string;
  superficie_total: string; superficies: Record<string, string>;
  otro_programa_beneficiado: string; otro_programa_detalle: string;
  mantenimiento_navidena_anio: string; declaratoria_no_litigio: boolean;
  representante_legal: string; mfs_modalidad: string;
};
type Datos502 = Record<string, string>;
type CampoError = { campo: string; mensaje: string };
type Concepto = { clave: string; nombre: string };
type ResumenPaso = {
  paso: number; completo: boolean; pendientes?: number; entregados?: number; total?: number;
  errores?: CampoError[]; faltantes?: string[];
};
type Resumen = { pasos: ResumenPaso[]; completo: boolean };

const PERSONAS_POR_TIPO: Record<string, (keyof Datos501["personas"])[]> = {
  propietario: ["solicitante", "segunda_beneficiaria"],
  poseedor: ["solicitante", "segunda_beneficiaria"],
  nucleo_agrario: ["solicitante", "secretario", "tesorero", "segunda_beneficiaria"],
  sociedad: ["solicitante", "secretario", "tesorero", "segunda_beneficiaria"],
  otro: ["solicitante", "secretario", "tesorero", "segunda_beneficiaria"],
};
const ETIQUETA_SOLICITANTE: Record<string, string> = {
  propietario: "Persona solicitante", poseedor: "Persona solicitante",
  nucleo_agrario: "Presidente(a)", sociedad: "Presidente(a)",
};
const GRUPOS = [
  "Mujeres",
  "Pueblos y comunidades indígenas",
  "Personas que se autoreconocen como afromexicanas",
  "Personas con enfermedades crónico degenerativas",
  "Víctimas u ofendidas en delitos con perspectiva de género",
  "Personas repatriadas",
  "Mujeres cuidadoras de hijas e hijos menores de mujeres privadas de la libertad",
  "Ninguno",
];
const PASOS = [
  "Solicitud Única (FO-PB-501)",
  "Registro de Información (FO-PB-502)",
  "Documentos: identidad y representación",
  "Documentos: propiedad, posesión y requisitos",
  "Revisar y enviar",
];
// Reglas de Operación MFS 2026, numeral 7.2 (el monto y el rango de superficie los revisa el servidor).
const MODALIDADES_MFS: [string, string][] = [
  ["1", "1. PMF maderable, más de 250 ha · $165,000"],
  ["2", "2. PMF maderable y no maderable, más de 250 ha · $175,000"],
  ["3", "3. PMF maderable, más de 95 y hasta 250 ha · $65,000"],
  ["4", "4. PMF maderable y no maderable, más de 95 y hasta 250 ha · $75,000"],
  ["5", "5. PMF maderable, más de 7 y hasta 95 ha · $30,000"],
  ["6", "6. PMF maderable y no maderable, más de 7 y hasta 95 ha · $30,000"],
  ["7", "7. Estudio técnico no maderable · $25,000"],
  ["8", "8. Documento Técnico Unificado · $175,000"],
  ["9", "9. Unidad de Manejo de Vida Silvestre · $30,000"],
  ["10", "10. Informe preventivo · $30,000"],
];
const DECLARATORIA = "Bajo protesta de decir verdad, manifiesto que el predio descrito en esta solicitud, no presenta problemas de litigio de cualquier índole, ni gravamen, así mismo manifiesto que la documentación que se presenta no es apócrifa o falsa, ni se cuenta con problemas de representación, ni conflictos sociales, además de no tener como condicionante por parte de las autoridades en materia forestal, la restauración de la superficie que se propone, derivado de autorizaciones de aprovechamiento forestal, de cambio de uso del suelo o de cualquier otro tipo, así como pago por servicios ambientales por concepto de captura de carbono de otras dependencias gubernamentales o no gubernamentales.";
const AVISO_PRIVACIDAD = "Los datos personales recabados se incorporan a las bases de datos personales de los programas de PROBOSQUE 2026 para cumplir los requisitos de participación y dar seguimiento. La entrega de los datos es obligatoria; sin ellos no se puede atender el trámite. Se entiende consentimiento si no manifiesta disconformidad. Derechos ARCO: Unidad de Transparencia y UIPPE de PROBOSQUE, Metepec, Estado de México; texto completo en el formato FO-PB-502.";

function registro(valor: unknown): Record<string, unknown> {
  return valor && typeof valor === "object" && !Array.isArray(valor)
    ? valor as Record<string, unknown> : {};
}

function texto(valor: unknown): string {
  return typeof valor === "string" || typeof valor === "number" ? String(valor) : "";
}

function crearDatos501(valor: unknown): Datos501 {
  const datos = registro(valor);
  const personas = registro(datos.personas);
  const superficies = registro(datos.superficies);
  const persona = (clave: string): Persona => {
    const fila = registro(personas[clave]);
    return {
      nombre: texto(fila.nombre),
      primer_apellido: texto(fila.primer_apellido),
      segundo_apellido: texto(fila.segundo_apellido),
    };
  };
  const grupos = Array.isArray(datos.grupos)
    ? datos.grupos.filter((grupo): grupo is string => typeof grupo === "string") : [];
  const refrendo = registro(datos.refrendo);
  const filas = Array.isArray(refrendo.folios) ? refrendo.folios : [];
  return {
    refrendo: {
      aplica: texto(refrendo.aplica),
      folios: filas.map((fila) => ({ anio: texto(registro(fila).anio), folio: texto(registro(fila).folio) })),
    },
    tipo_persona: texto(datos.tipo_persona),
    tipo_persona_otro: texto(datos.tipo_persona_otro),
    denominacion: texto(datos.denominacion),
    personas: {
      solicitante: persona("solicitante"),
      secretario: persona("secretario"),
      tesorero: persona("tesorero"),
      segunda_beneficiaria: persona("segunda_beneficiaria"),
    },
    grupos,
    predio_nombre: texto(datos.predio_nombre),
    predio_codigo_postal: texto(datos.predio_codigo_postal),
    poblacion_localidad: texto(datos.poblacion_localidad),
    pmf_vigente: texto(datos.pmf_vigente),
    cuenta_certificado: texto(datos.cuenta_certificado),
    tipo_certificado: texto(datos.tipo_certificado),
    superficie_total: texto(datos.superficie_total),
    superficies: Object.fromEntries(Object.entries(superficies).map(([key, item]) => [key, texto(item)])),
    otro_programa_beneficiado: texto(datos.otro_programa_beneficiado),
    otro_programa_detalle: texto(datos.otro_programa_detalle),
    mantenimiento_navidena_anio: texto(datos.mantenimiento_navidena_anio),
    declaratoria_no_litigio: datos.declaratoria_no_litigio === true,
    representante_legal: texto(datos.representante_legal),
    mfs_modalidad: texto(datos.mfs_modalidad),
  };
}

const EJEMPLOS: Record<string, string> = {
  nombre: "Ej. Juan Carlos", nombres: "Ej. Juan Carlos", primer_apellido: "Ej. Pérez",
  segundo_apellido: "Ej. García", telefono_fijo: "Ej. 7222345678 (10 dígitos)",
  telefono_celular: "Ej. 7221234567 (10 dígitos)",
};

const lista = (valores: string[]) => valores.map((valor) => [valor, valor] as [string, string]);

/** Fecha de nacimiento, sexo y entidad de nacimiento a partir de la identificación elegida. */
function conDeducidos(datos: Datos502): Datos502 {
  const deducidos = (datos.tipo_identificacion === "INE" ? desdeClaveElector(datos.folio_identificacion) : null)
    ?? desdeCurp(datos.curp);
  return deducidos ? { ...datos, ...deducidos } : datos;
}

function crearDatos502(valor: unknown): Datos502 {
  const datos = registro(valor);
  const campos = [
    "primer_apellido", "segundo_apellido", "nombres", "fecha_nacimiento", "sexo", "estado_civil",
    "grado_estudios", "tipo_identificacion", "folio_identificacion", "nacionalidad",
    "entidad_nacimiento", "curp", "telefono_fijo", "telefono_celular", "correo_electronico",
    "cuenta_red_social", "calle", "numero_exterior", "numero_interior", "colonia", "entre_calle",
    "y_calle", "otra_referencia", "localidad", "municipio", "entidad", "codigo_postal",
    "lugar_fecha", "nombre_beneficiario", "fecha_elaboracion", "lugar_elaboracion",
  ];
  const formulario: Datos502 = Object.fromEntries(campos.map((campo) => [campo, texto(datos[campo])]));
  formulario.tipo_identificacion ||= "INE";  // pedido del equipo: INE por defecto
  return formulario;
}

function Contenido() {
  const { id, numero } = useParams<{ id: string; numero: string }>();
  const router = useRouter();
  const paso = Math.min(5, Math.max(1, Number(numero) || 1));
  const [solicitud, setSolicitud] = useState<Solicitud | null>(null);
  const [datos501, setDatos501] = useState<Datos501>(crearDatos501(null));
  const [datos502, setDatos502] = useState<Datos502>(crearDatos502(null));
  const [aviso, setAviso] = useState(false);
  const [requisitos, setRequisitos] = useState<RequisitoSolicitud[]>([]);
  const [conceptos, setConceptos] = useState<Concepto[]>([]);
  const [resumen, setResumen] = useState<Resumen | null>(null);
  const [errores, setErrores] = useState<CampoError[]>([]);
  const [mensaje, setMensaje] = useState("");
  const [subiendo, setSubiendo] = useState("");
  const [guardando, setGuardando] = useState(false);
  const [autollenado, setAutollenado] = useState(false);
  const [cpDomicilio, setCpDomicilio] = useState<CodigoPostal | null>(null);
  const [cpPredio, setCpPredio] = useState<CodigoPostal | null>(null);
  const [errorCp, setErrorCp] = useState<Record<string, string>>({});

  const cargar = useCallback(async () => {
    const [detalle, listaRequisitos] = await Promise.all([
      api.obtener<Solicitud>(`/api/solicitudes/${id}`),
      api.obtener<RequisitoSolicitud[]>(`/api/solicitudes/${id}/requisitos`),
    ]);
    setSolicitud(detalle);
    const form501 = crearDatos501(detalle.datos_501);
    const form502 = crearDatos502(detalle.datos_502);
    const persona = form501.personas.solicitante;
    setDatos501(form501);
    setDatos502({
      ...form502,
      primer_apellido: form502.primer_apellido || persona.primer_apellido,
      segundo_apellido: form502.segundo_apellido || persona.segundo_apellido,
      nombres: form502.nombres || persona.nombre,
      municipio: form502.municipio || detalle.municipio,
      entidad: form502.entidad || "Estado de México",
      nacionalidad: form502.nacionalidad || "México",
    });
    setAviso(detalle.aviso_privacidad);
    setRequisitos(listaRequisitos);
  }, [id]);

  useEffect(() => {
    cargar().catch((error: Error) => setMensaje(error.message));
  }, [cargar]);

  useEffect(() => {
    api.obtener<{ autollenado: boolean }>("/api/solicitudes/configuracion")
      .then((respuesta) => setAutollenado(respuesta.autollenado)).catch(() => setAutollenado(false));
  }, []);

  const buscarCp = useCallback(async (cp: string, destino: "predio" | "domicilio") => {
    const guardar = destino === "predio" ? setCpPredio : setCpDomicilio;
    if (!/^\d{5}$/.test(cp)) {
      guardar(null);
      setErrorCp((actual) => ({ ...actual, [destino]: "" }));
      return;
    }
    try {
      const encontrado = await api.obtener<CodigoPostal>(`/api/solicitudes/catalogos/codigos-postales/${cp}`);
      guardar(encontrado);
      setErrorCp((actual) => ({ ...actual, [destino]: "" }));
    } catch {
      guardar(null);
      setErrorCp((actual) => ({ ...actual, [destino]: "El código postal no está en el catálogo de SEPOMEX." }));
    }
  }, []);

  useEffect(() => { void buscarCp(datos501.predio_codigo_postal, "predio"); },
    [datos501.predio_codigo_postal, buscarCp]);
  useEffect(() => { void buscarCp(datos502.codigo_postal, "domicilio"); },
    [datos502.codigo_postal, buscarCp]);

  // Al encontrar el CP del domicilio, la entidad y el municipio se toman del catálogo.
  useEffect(() => {
    if (!cpDomicilio || !editable) return;
    setDatos502((actual) => actual.entidad === cpDomicilio.estado && actual.municipio === cpDomicilio.municipio
      ? actual : { ...actual, entidad: cpDomicilio.estado, municipio: cpDomicilio.municipio });
  }, [cpDomicilio]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!solicitud || paso !== 1) return;
    const anio = solicitud.anio_convocatoria ? `&anio=${solicitud.anio_convocatoria}` : "";
    api.obtener<Concepto[]>(`/api/solicitudes/catalogos/conceptos?programa=${solicitud.programa_clave}${anio}`)
      .then(setConceptos)
      .catch((error: Error) => setMensaje(error.message));
  }, [solicitud, paso]);

  useEffect(() => {
    if (paso !== 5) return;
    api.obtener<Resumen>(`/api/solicitudes/${id}/resumen`)
      .then(setResumen)
      .catch((error: Error) => setMensaje(error.message));
  }, [id, paso]);

  const editable = solicitud?.estado === "borrador";
  const erroresPorCampo = useMemo(() => new Map(errores.map((error) => [error.campo, error.mensaje])), [errores]);
  const prefijo = paso === 1 ? "datos_501." : "datos_502.";

  function actualizarPersona(persona: keyof Datos501["personas"], campo: keyof Persona, valor: string) {
    setDatos501((actual) => ({
      ...actual,
      personas: { ...actual.personas, [persona]: { ...actual.personas[persona], [campo]: valor } },
    }));
  }

  async function autollenar() {
    setMensaje(""); setErrores([]);
    try {
      if (paso === 1) {
        const tipo = datos501.tipo_persona || "propietario";
        const respuesta = await api.accion<{ datos_501: unknown }>(
          `/api/solicitudes/${id}/autollenar/1?tipo_persona=${tipo}`);
        setDatos501(crearDatos501(respuesta.datos_501));
      } else if (paso === 2) {
        const respuesta = await api.accion<{ datos_502: unknown; aviso_privacidad: boolean }>(
          `/api/solicitudes/${id}/autollenar/2`);
        setDatos502(conDeducidos(crearDatos502(respuesta.datos_502)));
        setAviso(respuesta.aviso_privacidad);
      } else {
        await api.accion(`/api/solicitudes/${id}/autollenar/${paso}`);
        await cargar();
      }
      setMensaje("Datos de prueba cargados. Revisa y continúa: se aplican las mismas validaciones.");
    } catch (error) {
      setMensaje((error as Error).message);
    }
  }

  /** Solo desarrollo: al elegir INE se llena la clave de elector de prueba. */
  async function autollenarClaveElector() {
    try {
      const respuesta = await api.accion<{ datos_502: unknown }>(`/api/solicitudes/${id}/autollenar/2`);
      const prueba = crearDatos502(respuesta.datos_502);
      setDatos502((actual) => actual.tipo_identificacion !== "INE" ? actual
        : conDeducidos({ ...actual, folio_identificacion: prueba.folio_identificacion }));
    } catch (error) {
      setMensaje((error as Error).message);
    }
  }

  async function guardarActual(): Promise<void> {
    if (!editable) return;
    setGuardando(true);
    setErrores([]);
    try {
      const datos: { datos_501?: Datos501; datos_502?: Datos502; aviso_privacidad?: boolean } = {};
      if (paso === 1) datos.datos_501 = datos501;  // en el paso 3 la respuesta del representante se guarda al elegirla
      if (paso === 2) {
        datos.datos_502 = datos502;
        datos.aviso_privacidad = aviso;
      }
      if (datos.datos_501 || datos.datos_502) {
        await api.enviarJson(`/api/solicitudes/${id}`, datos, "PUT");
      }
      setMensaje("Borrador guardado.");
    } finally {
      setGuardando(false);
    }
  }

  async function continuar(evento?: FormEvent) {
    evento?.preventDefault();
    setMensaje("");
    setErrores([]);
    try {
      await guardarActual();
      if (paso < 5) {
        await api.accion(`/api/solicitudes/${id}/pasos/${paso}/validar`);
        router.push(`/solicitudes/${id}/paso/${paso + 1}`);
      } else {
        const enviada = await api.accion<Solicitud>(`/api/solicitudes/${id}/enviar`);
        router.push(`/solicitudes/${enviada.id}/confirmacion`);
      }
    } catch (error) {
      if (error instanceof ErrorApi) {
        setMensaje(error.message);
        setErrores(error.campos);
        const primera = error.campos[0]?.campo;
        if (primera) {
          window.setTimeout(() => {
            document.querySelector<HTMLElement>(`[data-campo="${CSS.escape(primera)}"]`)
              ?.scrollIntoView({ behavior: "smooth", block: "center" });
          }, 0);
        }
      } else {
        setMensaje((error as Error).message);
      }
    }
  }

  async function guardarBorrador() {
    try {
      await guardarActual();
    } catch (error) {
      setMensaje((error as Error).message);
    }
  }

  async function subirArchivo(requisito: string, evento: ChangeEvent<HTMLInputElement>) {
    const archivo = evento.target.files?.[0];
    if (!archivo) return;
    setSubiendo(requisito);
    setMensaje("");
    const formulario = new FormData();
    formulario.append("requisito", requisito);
    formulario.append("archivo", archivo);
    try {
      await api.enviarFormulario(`/api/solicitudes/${id}/documentos`, formulario);
      await cargar();
      setMensaje("Documento cargado correctamente.");
    } catch (error) {
      setMensaje((error as Error).message);
    } finally {
      setSubiendo("");
      evento.target.value = "";
    }
  }

  /** La respuesta se guarda al momento para mostrar u ocultar el documento 8. */
  async function cambiarRepresentante(valor: string) {
    const nuevos = { ...datos501, representante_legal: valor };
    setDatos501(nuevos);
    setErrores([]);
    try {
      await api.enviarJson(`/api/solicitudes/${id}`, { datos_501: nuevos }, "PUT");
      await cargar();
    } catch (error) {
      setMensaje((error as Error).message);
    }
  }

  async function quitarArchivo(requisito: string) {
    try {
      await api.accion(`/api/solicitudes/${id}/documentos/${requisito}`, "DELETE");
      await cargar();
      setMensaje("Documento quitado.");
    } catch (error) {
      setMensaje((error as Error).message);
    }
  }

  if (!solicitud) {
    return <div className="sprint2-page"><p>{mensaje || "Cargando solicitud…"}</p></div>;
  }

  const titulo = PASOS[paso - 1];
  const requisitosPaso = requisitos.filter((item) => {
    if (!item.aplica) return false;
    if (paso === 3) return item.grupo === "identidad_representacion" && item.numero !== 3;
    if (paso === 4) return item.grupo === "propiedad_modalidad" || item.grupo === "programa";
    return false;
  });

  return (
    <div className="sprint2-page solicitud-asistente">
      <header className="s2-titulo-paso">
        <div>
          <p className="eyebrow">HU-04 · HU-05 · HU-06 · Rol: persona solicitante · Paso {paso} de 5</p>
          <h1>{titulo}</h1>
          <p className="nota">Prefolio: <strong>{solicitud.prefolio ?? "—"}</strong>
            {solicitud.convocatoria && <> · Convocatoria: {solicitud.convocatoria.titulo}</>}</p>
        </div>
        <span className={`s2-etiqueta ${editable ? "s2-aviso" : "s2-exito"}`}>
          {editable ? "Borrador sin enviar" : solicitud.estado}
        </span>
      </header>
      <nav className="s2-pasos" aria-label="Pasos de la solicitud">
        {PASOS.map((nombre, indice) => (
          <Link
            key={nombre}
            href={`/solicitudes/${id}/paso/${indice + 1}`}
            aria-current={paso === indice + 1 ? "step" : undefined}
            className={paso === indice + 1 ? "activo" : ""}
          >
            {indice + 1} · {nombre}
          </Link>
        ))}
      </nav>

      {mensaje && <p className={`s2-mensaje${errores.length ? " error" : ""}`} role="status">{mensaje}</p>}
      {autollenado && editable && paso !== 5 && (
        <div className="s2-autollenado" role="note">
          <button type="button" className="s2-boton secundario" onClick={() => void autollenar()}>
            Autollenar con datos de prueba
          </button>
          <span className="s2-nota">Solo desarrollo (HABILITAR_AUTOLLENADO). No se salta ninguna validación.</span>
        </div>
      )}

      {paso === 1 && (
        <form className="s2-formulario-paso" onSubmit={(evento) => void continuar(evento)}>
          <Seccion titulo="Encabezado">
            <div className="s2-rejilla dos">
              <Campo etiqueta="Prefolio de la solicitud" valor={solicitud.prefolio ?? ""} soloLectura />
              <Campo etiqueta="Convocatoria" valor={solicitud.convocatoria?.titulo ?? ""} soloLectura />
            </div>
            <p className="s2-nota">El folio y la fecha de recepción los asigna el sistema cuando la Delegación recibe la solicitud.</p>
            <Refrendos solicitudId={id} refrendo={datos501.refrendo} anios={solicitud.anios_refrendo} editable={!!editable}
              errores={erroresPorCampo}
              onChange={(refrendo) => setDatos501((actual) => ({ ...actual, refrendo }))} />
          </Seccion>
          <Seccion titulo="I. Datos generales de la persona solicitante">
            <fieldset className="s2-campo-grupo" data-campo={`${prefijo}tipo_persona`}>
              <legend>I.1 Tipo de persona solicitante <Obligatorio /></legend>
              <div className="s2-opciones">
                {[
                  ["propietario", "Propietario"], ["poseedor", "Poseedor"],
                  ["nucleo_agrario", "Núcleo agrario"], ["sociedad", "Sociedad"], ["otro", "Otro"],
                ].map(([valor, etiqueta]) => (
                  <label className="s2-opcion" key={valor}>
                    <input type="radio" name="tipo_persona" value={valor}
                      checked={datos501.tipo_persona === valor} disabled={!editable}
                      onChange={() => setDatos501((actual) => ({ ...actual, tipo_persona: valor }))} />
                    {etiqueta}
                  </label>
                ))}
              </div>
              <ErrorCampo mensaje={erroresPorCampo.get(`${prefijo}tipo_persona`)} />
            </fieldset>
            {datos501.tipo_persona === "otro" && <Campo etiqueta="¿Cuál tipo de persona?"
              campo="datos_501.tipo_persona_otro" valor={datos501.tipo_persona_otro}
              error={erroresPorCampo.get("datos_501.tipo_persona_otro")} deshabilitado={!editable}
              onChange={(valor) => setDatos501((actual) => ({ ...actual, tipo_persona_otro: valor }))} />}
            {["nucleo_agrario", "sociedad"].includes(datos501.tipo_persona) && (
              <Campo etiqueta="I.2 Denominación o razón social" valor={datos501.denominacion}
                campo="datos_501.denominacion" error={erroresPorCampo.get("datos_501.denominacion")}
                deshabilitado={!editable}
                onChange={(valor) => setDatos501((actual) => ({ ...actual, denominacion: valor }))} />
            )}
            {(PERSONAS_POR_TIPO[datos501.tipo_persona] ?? ["solicitante", "segunda_beneficiaria"]).map((clave) => {
              const nombre = clave === "solicitante"
                ? (ETIQUETA_SOLICITANTE[datos501.tipo_persona] ?? "Persona solicitante / Presidente(a)")
                : clave === "secretario" ? "Secretario(a)" : clave === "tesorero" ? "Tesorero(a)"
                : "Segunda persona beneficiaria";
              return (
              <div className="s2-subseccion" key={clave}>
                <h3>{nombre}</h3>
                <div className="s2-rejilla tres">
                  {(["nombre", "primer_apellido", "segundo_apellido"] as const).map((campo) => (
                    <Campo key={campo} etiqueta={{
                      nombre: "Nombre(s)", primer_apellido: "Primer apellido",
                      segundo_apellido: "Segundo apellido",
                    }[campo]}
                      valor={datos501.personas[clave][campo]} deshabilitado={!editable}
                      ejemplo={EJEMPLOS[campo]}
                      campo={`datos_501.personas.${clave}.${campo}`}
                      error={erroresPorCampo.get(`datos_501.personas.${clave}.${campo}`)}
                      onChange={(valor) => actualizarPersona(clave, campo, valor)} />
                  ))}
                </div>
              </div>
              );
            })}
            <fieldset className="s2-campo-grupo" data-campo="datos_501.grupos">
              <legend>I.4 ¿La persona solicitante forma parte de alguno de estos grupos? <Obligatorio /></legend>
              <div className="s2-opciones">
                {GRUPOS.map((grupo) => (
                  <label className="s2-opcion" key={grupo}>
                    <input type="checkbox" checked={datos501.grupos.includes(grupo)} disabled={!editable}
                      onChange={(evento) => setDatos501((actual) => {
                        const grupos = grupo === "Ninguno"
                          ? (evento.target.checked ? [grupo] : [])
                          : evento.target.checked
                            ? [...actual.grupos.filter((item) => item !== "Ninguno"), grupo]
                            : actual.grupos.filter((item) => item !== grupo);
                        return { ...actual, grupos };
                      })} />
                    {grupo}
                  </label>
                ))}
              </div>
              <ErrorCampo mensaje={erroresPorCampo.get("datos_501.grupos")} />
            </fieldset>
          </Seccion>
          <Seccion titulo="II. Datos generales del predio">
            <div className="s2-rejilla dos">
              <Campo etiqueta="Nombre del predio (según documentación legal)" valor={datos501.predio_nombre}
                campo="datos_501.predio_nombre" error={erroresPorCampo.get("datos_501.predio_nombre")}
                deshabilitado={!editable}
                onChange={(valor) => setDatos501((actual) => ({ ...actual, predio_nombre: valor }))} />
              <Campo etiqueta="Municipio" valor={solicitud.municipio} soloLectura />
              <Campo etiqueta="Código postal del predio" valor={datos501.predio_codigo_postal}
                ejemplo="Ej. 50000 · sirve para buscar la localidad"
                campo="datos_501.predio_codigo_postal"
                error={erroresPorCampo.get("datos_501.predio_codigo_postal") || errorCp.predio
                  || (cpPredio && cpPredio.municipio !== solicitud.municipio
                    ? `El código postal es de ${cpPredio.municipio}, no de ${solicitud.municipio}.` : undefined)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos501((actual) => ({
                  ...actual, predio_codigo_postal: valor.replace(/\D/g, "").slice(0, 5),
                }))} />
              <SelectorAsentamiento etiqueta="Población o localidad" valor={datos501.poblacion_localidad}
                opciones={cpPredio && cpPredio.municipio === solicitud.municipio ? cpPredio.asentamientos : []}
                campo="datos_501.poblacion_localidad" error={erroresPorCampo.get("datos_501.poblacion_localidad")}
                deshabilitado={!editable}
                onChange={(valor) => setDatos501((actual) => ({ ...actual, poblacion_localidad: valor }))} />
              <Selector etiqueta="Predio con PMF vigente" valor={datos501.pmf_vigente}
                ayuda="PMF = Programa de Manejo Forestal"
                opciones={[["si", "Sí"], ["no", "No"]]} deshabilitado={!editable}
                onChange={(valor) => setDatos501((actual) => ({
                  ...actual, pmf_vigente: valor,
                  cuenta_certificado: valor === "si" ? actual.cuenta_certificado : "",
                  tipo_certificado: valor === "si" ? actual.tipo_certificado : "",
                }))} />
              {datos501.pmf_vigente === "si" && <Selector etiqueta="¿Cuenta con certificado?"
                valor={datos501.cuenta_certificado}
                opciones={[["si", "Sí"], ["no", "No"]]} deshabilitado={!editable}
                onChange={(valor) => setDatos501((actual) => ({
                  ...actual, cuenta_certificado: valor,
                  tipo_certificado: valor === "si" ? actual.tipo_certificado : "",
                }))} />}
              {datos501.pmf_vigente === "si" && datos501.cuenta_certificado === "si" && <Campo
                etiqueta="Tipo de certificado"
                valor={datos501.tipo_certificado} deshabilitado={!editable}
                campo="datos_501.tipo_certificado"
                error={erroresPorCampo.get("datos_501.tipo_certificado")}
                onChange={(valor) => setDatos501((actual) => ({ ...actual, tipo_certificado: valor }))} />}
            </div>
          </Seccion>
          <Seccion titulo={`III. Programa a solicitar · ${solicitud.programa}`}>
            <div className="s2-rejilla dos">
              <Campo etiqueta="Superficie total a incorporar (ha)" tipo="number" minimo="0.001"
                campo="datos_501.superficie_total" error={erroresPorCampo.get("datos_501.superficie_total")}
                valor={datos501.superficie_total} deshabilitado={!editable}
                onChange={(valor) => setDatos501((actual) => ({ ...actual, superficie_total: valor }))} />
            </div>
            {solicitud.programa_clave === "manejo_forestal_sustentable" && (
              <Selector etiqueta="Modalidad de apoyo (Estudios Técnicos Forestales)" valor={datos501.mfs_modalidad}
                opciones={MODALIDADES_MFS} deshabilitado={!editable} campo="datos_501.mfs_modalidad"
                error={erroresPorCampo.get("datos_501.mfs_modalidad")}
                onChange={(valor) => setDatos501((actual) => ({ ...actual, mfs_modalidad: valor }))} />
            )}
            {solicitud.programa_clave === "servicios_ambientales_hidrologicos" &&
              <p className="s2-nota">Se necesitan al menos 20 ha. El monto se conoce con el dictamen técnico, según la cuenca del predio.</p>}
            <div className="s2-rejilla tres">
              {conceptos.map((concepto) => (
                <Campo key={concepto.clave} etiqueta={`${concepto.nombre} (ha)`} tipo="number" minimo="0"
                  campo={`datos_501.superficies.${concepto.clave}`}
                  error={erroresPorCampo.get(`datos_501.superficies.${concepto.clave}`)}
                  valor={datos501.superficies[concepto.clave] ?? ""} deshabilitado={!editable}
                  onChange={(valor) => setDatos501((actual) => ({
                    ...actual, superficies: { ...actual.superficies, [concepto.clave]: valor },
                  }))} />
              ))}
            </div>
            {solicitud.programa_clave === "plantaciones_sustentables" && (
              <div className="s2-rejilla dos">
                <Campo etiqueta="Año de establecimiento de plantación navideña"
                  valor={datos501.mantenimiento_navidena_anio} deshabilitado={!editable}
                  onChange={(valor) => setDatos501((actual) => ({ ...actual, mantenimiento_navidena_anio: valor }))} />
                <Selector etiqueta="¿El predio fue beneficiado por otro programa con el mismo propósito?"
                  valor={datos501.otro_programa_beneficiado} opciones={[["si", "Sí"], ["no", "No"]]}
                  deshabilitado={!editable}
                  onChange={(valor) => setDatos501((actual) => ({ ...actual, otro_programa_beneficiado: valor }))} />
                {datos501.otro_programa_beneficiado === "si" && <Campo
                  etiqueta="¿Cuál programa y dónde?" valor={datos501.otro_programa_detalle}
                  deshabilitado={!editable}
                  onChange={(valor) => setDatos501((actual) => ({ ...actual, otro_programa_detalle: valor }))} />}
              </div>
            )}
            <ContadorSuperficie total={datos501.superficie_total} superficies={datos501.superficies}
              error={erroresPorCampo.get("datos_501.superficies")} />
          </Seccion>
          <Seccion titulo="Declaratoria de no litigio ni condicionante">
            <div className="s2-declaratoria-texto" data-campo="declaratoria-texto">
              <strong>Declaratoria (formato FO-PB-501-A)</strong>
              <p>{DECLARATORIA}</p>
            </div>
            <label className="s2-opcion s2-declaratoria" data-campo="datos_501.declaratoria_no_litigio">
              <input type="checkbox" checked={datos501.declaratoria_no_litigio} disabled={!editable}
                onChange={(evento) => setDatos501((actual) => ({
                  ...actual, declaratoria_no_litigio: evento.target.checked,
                }))} />
              Declaro bajo protesta de decir verdad que el predio no se encuentra en litigio ni tiene condicionante.
              <Obligatorio />
            </label>
            <ErrorCampo mensaje={erroresPorCampo.get("datos_501.declaratoria_no_litigio")} />
            <p className="s2-nota">El trámite es gratuito.</p>
          </Seccion>
          <Navegacion paso={paso} id={id} editable={!!editable} guardando={guardando}
            guardar={guardarBorrador} continuar={continuar} />
        </form>
      )}

      {paso === 2 && (
        <form className="s2-formulario-paso" onSubmit={(evento) => void continuar(evento)}>
          <Seccion titulo="Encabezado">
            <div className="s2-rejilla dos">
              <Campo etiqueta="Prefolio de la solicitud" valor={solicitud.prefolio ?? ""} soloLectura />
              <Campo etiqueta="Convocatoria" valor={solicitud.convocatoria?.titulo ?? ""} soloLectura />
            </div>
            <ResumenRefrendos refrendo={datos501.refrendo} />
          </Seccion>
          <Seccion titulo="Datos de la persona solicitante y/o beneficiaria">
            <div className="s2-rejilla tres">
              {([
                ["primer_apellido", "Primer apellido"], ["segundo_apellido", "Segundo apellido"],
                ["nombres", "Nombre(s)"],
              ] as const).map(([campo, etiqueta]) => (
                <Campo key={campo} etiqueta={etiqueta} valor={datos502[campo]} ejemplo={EJEMPLOS[campo]}
                  campo={`${prefijo}${campo}`} error={erroresPorCampo.get(`${prefijo}${campo}`)}
                  deshabilitado={!editable}
                  onChange={(valor) => setDatos502((actual) => ({ ...actual, [campo]: valor }))} />
              ))}
              <Campo etiqueta="Fecha de nacimiento" tipo="date" valor={datos502.fecha_nacimiento}
                campo={`${prefijo}fecha_nacimiento`} error={erroresPorCampo.get(`${prefijo}fecha_nacimiento`)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => ({ ...actual, fecha_nacimiento: valor }))} />
              <Selector etiqueta="Estado civil" valor={datos502.estado_civil} opciones={lista(ESTADOS_CIVILES)}
                campo={`${prefijo}estado_civil`} error={erroresPorCampo.get(`${prefijo}estado_civil`)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => ({ ...actual, estado_civil: valor }))} />
              <Selector etiqueta="Grado de estudios" valor={datos502.grado_estudios} opciones={lista(GRADOS_ESTUDIO)}
                campo={`${prefijo}grado_estudios`} error={erroresPorCampo.get(`${prefijo}grado_estudios`)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => ({ ...actual, grado_estudios: valor }))} />
              <Selector etiqueta="Tipo de identificación oficial" valor={datos502.tipo_identificacion}
                opciones={TIPOS_IDENTIFICACION}
                campo={`${prefijo}tipo_identificacion`} error={erroresPorCampo.get(`${prefijo}tipo_identificacion`)}
                deshabilitado={!editable}
                onChange={(valor) => {
                  setDatos502((actual) => conDeducidos({ ...actual, tipo_identificacion: valor, folio_identificacion: "" }));
                  if (autollenado && valor === "INE") void autollenarClaveElector();
                }} />
              <Campo etiqueta={datos502.tipo_identificacion === "INE"
                  ? "Clave de elector (18 caracteres)" : "Clave o folio del documento oficial"}
                valor={datos502.folio_identificacion}
                ejemplo={datos502.tipo_identificacion === "INE" ? "Ej. PRGRJN84031515H400"
                  : datos502.tipo_identificacion === "Pasaporte" ? "Ej. G12345678" : "Elige primero el tipo"}
                campo={`${prefijo}folio_identificacion`} error={erroresPorCampo.get(`${prefijo}folio_identificacion`)}
                deshabilitado={!editable || !datos502.tipo_identificacion}
                onChange={(valor) => setDatos502((actual) => conDeducidos({
                  ...actual, folio_identificacion: valor.toUpperCase().replace(/\s/g, "").slice(0, 18),
                }))} />
              <Selector etiqueta="Nacionalidad" valor={datos502.nacionalidad} opciones={lista(PAISES)}
                campo={`${prefijo}nacionalidad`} error={erroresPorCampo.get(`${prefijo}nacionalidad`)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => ({ ...actual, nacionalidad: valor }))} />
              <Selector etiqueta="Entidad de nacimiento" valor={datos502.entidad_nacimiento}
                opciones={lista([...ENTIDADES, EXTRANJERO])}
                campo={`${prefijo}entidad_nacimiento`} error={erroresPorCampo.get(`${prefijo}entidad_nacimiento`)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => ({ ...actual, entidad_nacimiento: valor }))} />
              <Campo etiqueta="Clave Única de Registro de Población (CURP)" valor={datos502.curp}
                ejemplo="Ej. PEGJ840315HMCRRN08"
                campo={`${prefijo}curp`} error={erroresPorCampo.get(`${prefijo}curp`)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => {
                  const curp = valor.toUpperCase().replace(/\s/g, "").slice(0, 18);
                  return conDeducidos({
                    ...actual, curp,
                    folio_identificacion: actual.folio_identificacion,
                  });
                })} />
              {([
                ["telefono_fijo", "Teléfono fijo (opcional)", "text"],
                ["telefono_celular", "Teléfono celular", "text"],
                ["correo_electronico", "Correo electrónico", "email"],
                ["cuenta_red_social", "Cuenta de red social (opcional)", "text"],
              ] as const).map(([campo, etiqueta, tipo]) => (
                <Campo key={campo} etiqueta={etiqueta} valor={datos502[campo]} tipo={tipo}
                  ejemplo={EJEMPLOS[campo]}
                  campo={`${prefijo}${campo}`} error={erroresPorCampo.get(`${prefijo}${campo}`)}
                  deshabilitado={!editable}
                  onChange={(valor) => setDatos502((actual) => ({ ...actual, [campo]: valor }))} />
              ))}
            </div>
            <p className="s2-nota">La fecha de nacimiento, el sexo y la entidad de nacimiento se toman de la CURP o de la clave de elector{datos502.sexo ? ` (sexo: ${datos502.sexo === "H" ? "Hombre" : "Mujer"})` : ""}. Revisa que coincidan con tu identificación.</p>
            <p className="s2-nota">El formato indica que es obligatorio llenar todos los campos, corroborando la información con la identificación oficial o el comprobante de domicilio.</p>
          </Seccion>
          <Seccion titulo="Domicilio">
            <div className="s2-rejilla cuatro">
              <Campo etiqueta="Código postal" valor={datos502.codigo_postal} ejemplo="Ej. 50000"
                campo={`${prefijo}codigo_postal`}
                error={erroresPorCampo.get(`${prefijo}codigo_postal`) || errorCp.domicilio || undefined}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => ({
                  ...actual, codigo_postal: valor.replace(/\D/g, "").slice(0, 5),
                }))} />
              <Campo etiqueta="Entidad" valor={datos502.entidad} soloLectura
                campo={`${prefijo}entidad`} error={erroresPorCampo.get(`${prefijo}entidad`)} />
              <Campo etiqueta="Municipio" valor={datos502.municipio} soloLectura
                campo={`${prefijo}municipio`} error={erroresPorCampo.get(`${prefijo}municipio`)} />
              <SelectorAsentamiento etiqueta="Colonia" valor={datos502.colonia}
                opciones={cpDomicilio?.asentamientos ?? []}
                campo={`${prefijo}colonia`} error={erroresPorCampo.get(`${prefijo}colonia`)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => ({ ...actual, colonia: valor }))} />
              <SelectorAsentamiento etiqueta="Localidad" valor={datos502.localidad}
                opciones={cpDomicilio?.asentamientos ?? []}
                campo={`${prefijo}localidad`} error={erroresPorCampo.get(`${prefijo}localidad`)}
                deshabilitado={!editable}
                onChange={(valor) => setDatos502((actual) => ({ ...actual, localidad: valor }))} />
              {([
                ["calle", "Calle"], ["numero_exterior", "Número exterior"],
                ["numero_interior", "Número interior (opcional)"],
                ["entre_calle", "Entre calle (opcional)"], ["y_calle", "Y calle (opcional)"],
                ["otra_referencia", "Otra referencia (opcional)"],
              ] as const).map(([campo, etiqueta]) => (
                <Campo key={campo} etiqueta={etiqueta} valor={datos502[campo]}
                  campo={`${prefijo}${campo}`} error={erroresPorCampo.get(`${prefijo}${campo}`)}
                  deshabilitado={!editable}
                  onChange={(valor) => setDatos502((actual) => ({ ...actual, [campo]: valor }))} />
              ))}
            </div>
            <p className="s2-nota">Escribe el código postal: la entidad y el municipio se llenan solos y la colonia se elige de la lista (catálogo de SEPOMEX). Si no aparece, elige «Otra» y escríbela.</p>
          </Seccion>
          <Seccion titulo="Aviso de privacidad">
            <p className="s2-nota">{AVISO_PRIVACIDAD}</p>
            <label className="s2-opcion">
              <input type="checkbox" checked={aviso} disabled={!editable}
                onChange={(evento) => setAviso(evento.target.checked)} />
              He leído el aviso de privacidad y autorizo el correo electrónico capturado para oír y recibir notificaciones.
              <Obligatorio />
            </label>
            <ErrorCampo mensaje={erroresPorCampo.get("aviso_privacidad")} />
            <div className="s2-rejilla dos">
              <Campo etiqueta="Lugar y fecha de elaboración"
                valor={datos502.lugar_fecha || `${datos502.municipio || solicitud.municipio}, Estado de México · la fecha la asigna el sistema al guardar y enviar`}
                soloLectura />
              <Campo etiqueta="Nombre de la persona solicitante y/o beneficiaria"
                valor={[datos502.nombres, datos502.primer_apellido, datos502.segundo_apellido].filter(Boolean).join(" ")
                  || solicitud.nombre_solicitante}
                soloLectura />
            </div>
            <p className="s2-nota">La representación de la firma en el sistema está por confirmar. El trámite es gratuito.</p>
          </Seccion>
          <Navegacion paso={paso} id={id} editable={!!editable} guardando={guardando}
            guardar={guardarBorrador} continuar={continuar} />
        </form>
      )}

      {(paso === 3 || paso === 4) && (
        <div className="s2-formulario-paso">
          {paso === 3 && <Seccion titulo="Documentos a adjuntar (numeración del comprobante FO-PB-501-A)">
            {requisitosPaso.filter((item) => item.clave !== "representacion_legal").map((item) => (
              <FilaDocumento key={item.clave} item={item} editable={!!editable} subiendo={subiendo === item.clave}
                subir={(evento) => void subirArchivo(item.clave, evento)}
                quitar={() => void quitarArchivo(item.clave)} />
            ))}
            <fieldset className="s2-campo-grupo" data-campo="datos_501.representante_legal">
              <legend>¿Alguien hace este trámite en tu nombre como representante legal?</legend>
              <div className="s2-opciones">
                {([["si", "Sí, tengo representante legal"], ["no", "No, lo hago yo"]] as const).map(([valor, etiqueta]) => (
                  <label key={valor}>
                    <input type="radio" name="representante_legal" value={valor}
                      checked={datos501.representante_legal === valor} disabled={!editable}
                      onChange={() => void cambiarRepresentante(valor)} />
                    {etiqueta}
                  </label>
                ))}
              </div>
              <ErrorCampo mensaje={erroresPorCampo.get("datos_501.representante_legal")} />
            </fieldset>
            {requisitosPaso.filter((item) => item.clave === "representacion_legal").map((item) => (
              <FilaDocumento key={item.clave} item={item} editable={!!editable} subiendo={subiendo === item.clave}
                subir={(evento) => void subirArchivo(item.clave, evento)}
                quitar={() => void quitarArchivo(item.clave)} />
            ))}
            <p className="s2-nota">Solo se muestran los documentos que te corresponden según el tipo de persona que elegiste en la Solicitud Única. Los refrendos pueden citar el folio del expediente en lugar de adjuntarse.</p>
          </Seccion>}
          {paso === 4 && <>
            <Seccion titulo="Documentos de propiedad o posesión">
              {requisitosPaso.filter((item) => item.grupo === "propiedad_modalidad").map((item) => (
                <FilaDocumento key={item.clave} item={item} editable={!!editable} subiendo={subiendo === item.clave}
                  subir={(evento) => void subirArchivo(item.clave, evento)}
                  quitar={() => void quitarArchivo(item.clave)} />
              ))}
            </Seccion>
            <Seccion titulo="Requisitos según el programa elegido en la Solicitud Única">
              {requisitosPaso.filter((item) => item.grupo === "programa").map((item) => (
                <FilaDocumento key={item.clave} item={item} editable={!!editable} subiendo={subiendo === item.clave}
                  subir={(evento) => void subirArchivo(item.clave, evento)}
                  quitar={() => void quitarArchivo(item.clave)} />
              ))}
              {solicitud.programa_clave === "plantaciones_sustentables" &&
                <p className="s2-nota">Los requisitos específicos de Plantaciones Sustentables están por confirmar.</p>}
              <p className="s2-nota">Solo se muestran los documentos que te corresponden según tu tipo de persona y el programa elegido. El Registro de Información (documento 3) se llena en línea en el paso 2 y no se adjunta.</p>
            </Seccion>
          </>}
          <Navegacion paso={paso} id={id} editable={!!editable} guardando={guardando}
            guardar={guardarBorrador} continuar={continuar} />
        </div>
      )}

      {paso === 5 && (
        <div className="s2-formulario-paso">
          <Seccion titulo="Estado de cada parte de la solicitud">
            {resumen?.pasos.slice(0, 4).map((parte) => (
              <div className="s2-fila-resumen" key={parte.paso}>
                <span>{PASOS[parte.paso - 1]}</span>
                <span className="s2-resumen-detalle">
                  {parte.paso <= 2 ? `${parte.pendientes ?? 0} campos obligatorios pendientes`
                    : `${parte.entregados ?? 0} de ${parte.total ?? 0}`}
                </span>
                <span className={`s2-etiqueta ${parte.completo ? "s2-exito" : "s2-error"}`}>
                  {parte.completo ? "Completo" : "Incompleto"}
                </span>
                <Link href={`/solicitudes/${id}/paso/${parte.paso}`}>Editar</Link>
              </div>
            ))}
            {resumen && !resumen.completo && (
              <p className="s2-mensaje error">No se puede enviar mientras falten datos o documentos obligatorios.</p>
            )}
          </Seccion>
          <Navegacion paso={paso} id={id} editable={!!editable} guardando={guardando}
            guardar={guardarBorrador} continuar={continuar} deshabilitado={!editable || !resumen?.completo} />
        </div>
      )}
    </div>
  );
}

function Seccion({ titulo, children }: { titulo: string; children: ReactNode }) {
  return <section className="s2-seccion"><h2>{titulo}</h2><div className="s2-seccion-contenido">{children}</div></section>;
}

function Obligatorio() {
  return <span className="s2-obligatorio">Obligatorio</span>;
}

function ErrorCampo({ mensaje }: { mensaje?: string }) {
  return mensaje ? <span className="s2-error-campo">{mensaje}</span> : null;
}

function Campo({ etiqueta, valor, onChange, tipo = "text", minimo, campo, error, soloLectura, deshabilitado, ejemplo }:
  { etiqueta: string; valor: string; onChange?: (valor: string) => void; tipo?: string; minimo?: string;
    campo?: string; error?: string; soloLectura?: boolean; deshabilitado?: boolean; ejemplo?: string }) {
  return (
    <label className="s2-campo" data-campo={campo}>
      <span>{etiqueta}</span>
      <input type={tipo} value={valor} min={minimo} readOnly={soloLectura} disabled={deshabilitado}
        placeholder={ejemplo}
        aria-invalid={!!error} onChange={(evento) => onChange?.(evento.target.value)} />
      <ErrorCampo mensaje={error} />
    </label>
  );
}

function Selector({ etiqueta, valor, opciones, onChange, deshabilitado, ayuda, campo, error }:
  { etiqueta: string; valor: string; opciones: [string, string][]; onChange: (valor: string) => void;
    deshabilitado?: boolean; ayuda?: string; campo?: string; error?: string }) {
  return (
    <label className="s2-campo" data-campo={campo}>
      <span>{etiqueta}{ayuda && <span className="s2-ayuda" title={ayuda} aria-label={ayuda} tabIndex={0}> ⓘ</span>}</span>
      <select value={valor} disabled={deshabilitado} aria-invalid={!!error}
        onChange={(evento) => onChange(evento.target.value)}>
        <option value="">Selecciona una opción</option>
        {opciones.map(([clave, nombre]) => <option key={clave} value={clave}>{nombre}</option>)}
      </select>
      <ErrorCampo mensaje={error} />
    </label>
  );
}

const OTRA = "__otra__";

/** Lista de asentamientos del código postal (SEPOMEX) con opción «Otra» para escribirla. */
function SelectorAsentamiento({ etiqueta, valor, opciones, onChange, deshabilitado, campo, error }:
  { etiqueta: string; valor: string; opciones: string[]; onChange: (valor: string) => void;
    deshabilitado?: boolean; campo?: string; error?: string }) {
  const [escribiendo, setEscribiendo] = useState(false);
  const libre = escribiendo || !opciones.length || (!!valor && !opciones.includes(valor));
  if (!opciones.length) {
    return <Campo etiqueta={etiqueta} valor={valor} campo={campo} error={error} deshabilitado={deshabilitado}
      ejemplo="Escribe primero el código postal" onChange={onChange} />;
  }
  return (
    <label className="s2-campo" data-campo={campo}>
      <span>{etiqueta}</span>
      <select value={libre ? OTRA : valor} disabled={deshabilitado} aria-invalid={!!error}
        onChange={(evento) => {
          const elegido = evento.target.value;
          setEscribiendo(elegido === OTRA);
          onChange(elegido === OTRA ? "" : elegido);
        }}>
        <option value="">Selecciona una opción</option>
        {opciones.map((nombre) => <option key={nombre} value={nombre}>{nombre}</option>)}
        <option value={OTRA}>Otra (escribirla)</option>
      </select>
      {libre && <input type="text" value={valor} disabled={deshabilitado} aria-label={`${etiqueta} (otra)`}
        placeholder="Escribe el nombre" onChange={(evento) => onChange(evento.target.value)} />}
      <ErrorCampo mensaje={error} />
    </label>
  );
}

/** Folios de refrendo/mantenimiento: lista dinámica sobre los tres años previos a la convocatoria. */
function Refrendos({ solicitudId, refrendo, anios, editable, errores, onChange }:
  { solicitudId: string; refrendo: Refrendo; anios: number[]; editable: boolean; errores: Map<string, string>;
    onChange: (refrendo: Refrendo) => void }) {
  const [hallazgos, setHallazgos] = useState<Record<number, string>>({});
  async function buscar(indice: number) {
    const fila = refrendo.folios[indice];
    try {
      const r = await api.enviarJson<{ nombre: string; predio: string; municipio: string; superficie_ha: string | null }>(
        `/api/solicitudes/${solicitudId}/refrendo/buscar`, { anio: fila.anio, folio: fila.folio });
      setHallazgos((h) => ({ ...h, [indice]: `Encontrado: ${r.nombre} · ${r.predio} · ${r.municipio}${r.superficie_ha ? ` · ${r.superficie_ha} ha` : ""}. Revisa que los datos coincidan.` }));
    } catch (e) { setHallazgos((h) => ({ ...h, [indice]: (e as Error).message })); }
  }
  const usados = refrendo.folios.map((fila) => fila.anio);
  const libres = anios.filter((anio) => !usados.includes(String(anio)));
  return (
    <div className="s2-refrendos" data-campo="datos_501.refrendo">
      <Selector etiqueta="¿Es refrendo o mantenimiento?" valor={refrendo.aplica} deshabilitado={!editable}
        opciones={[["si", "Sí"], ["no", "No"]]}
        onChange={(aplica) => onChange({ aplica, folios: aplica === "si" ? refrendo.folios : [] })} />
      {refrendo.aplica === "si" && <>
        {refrendo.folios.map((fila, indice) => (
          <div className="s2-refrendo-fila" key={indice}>
            <Selector etiqueta="Año" valor={fila.anio} deshabilitado={!editable}
              campo={`datos_501.refrendo.folios.${indice}.anio`}
              error={errores.get(`datos_501.refrendo.folios.${indice}.anio`)}
              opciones={anios.filter((anio) => String(anio) === fila.anio || libres.includes(anio))
                .map((anio) => [String(anio), String(anio)] as [string, string])}
              onChange={(anio) => onChange({ ...refrendo, folios: refrendo.folios.map((f, i) => i === indice ? { ...f, anio } : f) })} />
            <Campo etiqueta="Folio de refrendo/mantenimiento" valor={fila.folio} deshabilitado={!editable}
              campo={`datos_501.refrendo.folios.${indice}.folio`}
              error={errores.get(`datos_501.refrendo.folios.${indice}.folio`)}
              onChange={(folio) => onChange({ ...refrendo, folios: refrendo.folios.map((f, i) => i === indice ? { ...f, folio } : f) })} />
            {editable && <button type="button" className="s2-boton secundario" disabled={!fila.folio.trim()}
              onClick={() => void buscar(indice)}>Buscar</button>}
            {editable && <button type="button" className="s2-boton secundario"
              onClick={() => onChange({ ...refrendo, folios: refrendo.folios.filter((_, i) => i !== indice) })}>Quitar</button>}
            {hallazgos[indice] && <p className="s2-nota" role="status">{hallazgos[indice]}</p>}
          </div>
        ))}
        {editable && !!libres.length && <button type="button" className="s2-boton secundario"
          onClick={() => onChange({ ...refrendo, folios: [...refrendo.folios, { anio: String(libres[0]), folio: "" }] })}>
          Agregar folio de refrendo</button>}
        <p className="s2-nota">Años elegibles (tres previos a la convocatoria): {anios.join(", ")}.</p>
        <ErrorCampo mensaje={errores.get("datos_501.refrendo")} />
      </>}
    </div>
  );
}

function ResumenRefrendos({ refrendo }: { refrendo: Refrendo }) {
  if (refrendo.aplica !== "si" || !refrendo.folios.length) {
    return <p className="s2-nota">Refrendo o mantenimiento: {refrendo.aplica === "si" ? "sin folios capturados" : "no aplica"} (se captura en el paso 1).</p>;
  }
  return <div className="s2-rejilla cuatro">{refrendo.folios.map((fila) => (
    <Campo key={fila.anio} etiqueta={`Folio de refrendo/mantenimiento ${fila.anio}`} valor={fila.folio} soloLectura />
  ))}</div>;
}

function ContadorSuperficie({ total, superficies, error }:
  { total: string; superficies: Record<string, string>; error?: string }) {
  const suma = Object.values(superficies).reduce((acc, valor) => acc + (parseFloat(valor) || 0), 0);
  const meta = parseFloat(total) || 0;
  const diferencia = Math.round((meta - suma) * 1000) / 1000;
  const cuadra = meta > 0 && Math.abs(diferencia) < 0.0005;
  return (
    <div className={`s2-contador ${cuadra ? "s2-exito" : "s2-aviso"}`} role="status" data-campo="datos_501.superficies">
      Suma de conceptos: <strong>{Math.round(suma * 1000) / 1000} ha</strong> de <strong>{meta} ha</strong>
      {" · "}{cuadra ? "cuadra con la superficie total"
        : diferencia > 0 ? `faltan ${diferencia} ha` : `sobran ${Math.abs(diferencia)} ha`}
      <ErrorCampo mensaje={error} />
    </div>
  );
}

function FilaDocumento({ item, editable, subiendo, subir, quitar }:
  { item: RequisitoSolicitud; editable: boolean; subiendo: boolean;
    subir: (evento: ChangeEvent<HTMLInputElement>) => void; quitar: () => void }) {
  const estado = subiendo ? "Subiendo…" : item.entregado ? "Cargado"
    : item.aplica ? "Pendiente" : "No aplica para tu tipo de persona";
  const bytes = item.archivo_tamano ? `${(item.archivo_tamano / 1024 / 1024).toFixed(2)} MB` : "";
  return (
    <div className={`s2-fila-documento${item.aplica ? "" : " no-aplica"}`}>
      <span className="s2-numero">{item.numero ?? "·"}</span>
      <div className="s2-documento-nombre">
        <strong>{item.nombre}</strong>
        {item.descripcion && <span>{item.descripcion}</span>}
        {item.archivo_nombre && <span>{item.archivo_nombre} · {bytes}</span>}
        {item.observacion && <span className="s2-motivo">{item.observacion}</span>}
        {item.entregado && item.url_archivo && <span className="acciones">
          <a href={item.url_archivo} target="_blank" rel="noreferrer">Ver / descargar</a>
          {editable && <button className="s2-enlace" type="button" onClick={quitar}>Quitar</button>}
        </span>}
      </div>
      <div className="s2-selector-archivo">
        {item.aplica && editable && <label className="s2-boton-archivo">
          {item.entregado ? "Reemplazar archivo" : "Seleccionar archivo"}
          <input type="file" accept=".pdf,.jpg,.jpeg,.png,application/pdf,image/jpeg,image/png"
            disabled={subiendo} onChange={subir} />
        </label>}
        {item.aplica && editable && <span>PDF, JPG o PNG · máximo 10 MB</span>}
      </div>
      <span className={`s2-etiqueta ${!item.aplica ? "s2-neutro" : item.entregado || subiendo ? "s2-exito" : "s2-aviso"}`}>
        {estado}
      </span>
    </div>
  );
}

function Navegacion({ paso, id, editable, guardando, guardar, continuar, deshabilitado = false }:
  { paso: number; id: string; editable: boolean; guardando: boolean; guardar: () => void;
    continuar: () => void; deshabilitado?: boolean }) {
  const anterior = paso === 1 ? "/solicitudes" : `/solicitudes/${id}/paso/${paso - 1}`;
  return (
    <div className="s2-navegacion">
      <div className="s2-navegacion-izquierda">
        {paso === 1 && <Link className="s2-boton secundario" href="/solicitudes">Cancelar</Link>}
        <Link className="s2-boton secundario" href={anterior}>← Anterior</Link>
      </div>
      <div className="s2-navegacion-derecha">
        {editable && <button className="s2-boton secundario" type="button" disabled={guardando}
          onClick={guardar}>{guardando ? "Guardando…" : "Guardar borrador"}</button>}
        {editable && <button className="s2-boton primario" type="button"
          disabled={guardando || deshabilitado} onClick={() => void continuar()}>
          {paso === 5 ? "Enviar solicitud y obtener acuse →" : "Guardar y continuar →"}
        </button>}
      </div>
    </div>
  );
}

export default function PasoSolicitud() {
  return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>;
}
