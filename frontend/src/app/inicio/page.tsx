"use client";
import Link from "next/link";
import { Icono, type NombreIcono } from "@/compartido/Icono";
import { Contador, usePendientes, type Pendiente } from "@/compartido/Pendientes";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

/** Acción de un botón desplegable; con `permiso`, solo la ve quien lo tiene. */
type Opcion = { texto: string; icono: NombreIcono; ruta: string; permiso?: string };

/** Secciones en el orden del proceso. Las claves son las de los bloques que entrega la API según el rol. */
const SECCIONES: { titulo: string; bloques: string[] }[] = [
  { titulo: "Convocatorias", bloques: ["consultar_convocatorias", "publicaciones"] },
  { titulo: "Solicitudes y expedientes",
    bloques: ["mis_solicitudes", "recepcion", "plazos", "expedientes_delegacion", "expedientes_todos"] },
  { titulo: "Trabajo de campo", bloques: ["visitas", "poligonos"] },
  { titulo: "Dictamen y selección", bloques: ["dictamenes", "juridico", "priorizacion", "comite", "resultados"] },
  { titulo: "Contrato y pagos", bloques: ["contratos", "apoyos", "pagos"] },
  { titulo: "Seguimiento y cierre", bloques: ["verificaciones", "incidencias", "sustituciones", "cierre"] },
  { titulo: "Mi cuenta", bloques: ["perfil"] },
];

const BOTONES: Record<string, { icono: NombreIcono; opciones: Opcion[] }> = {
  consultar_convocatorias: { icono: "lupa", opciones: [
    { texto: "Ver programas y requisitos", icono: "ojo", ruta: "/" },
  ] },
  publicaciones: { icono: "megafono", opciones: [
    { texto: "Nueva publicación", icono: "mas", ruta: "/admin/publicaciones/nueva" },
    { texto: "Ver y editar publicaciones", icono: "pluma", ruta: "/admin/publicaciones" },
  ] },
  mis_solicitudes: { icono: "hoja", opciones: [
    { texto: "Nueva solicitud", icono: "mas", ruta: "/solicitudes/nueva" },
    { texto: "Continuar o consultar mis solicitudes", icono: "carpeta", ruta: "/solicitudes" },
    { texto: "Consultar mi resultado", icono: "trofeo", ruta: "/mi-resultado" },
    { texto: "Ver mis pagos", icono: "dinero", ruta: "/mis-pagos" },
    { texto: "Entregar el informe final", icono: "portapapeles", ruta: "/informe-final" },
  ] },
  recepcion: { icono: "bandeja", opciones: [
    { texto: "Revisar y recibir solicitudes", icono: "portapapeles", ruta: "/recepcion" },
  ] },
  plazos: { icono: "reloj", opciones: [
    { texto: "Ver días restantes por faltantes", icono: "reloj", ruta: "/plazos" },
  ] },
  expedientes_delegacion: { icono: "carpeta", opciones: [
    { texto: "Ver expedientes de mi delegación", icono: "ojo", ruta: "/expedientes" },
  ] },
  expedientes_todos: { icono: "carpeta", opciones: [
    { texto: "Ver todos los expedientes", icono: "ojo", ruta: "/expedientes" },
  ] },
  visitas: { icono: "ubicacion", opciones: [
    { texto: "Ver la cola de visitas", icono: "orden", ruta: "/visitas" },
    { texto: "Registrar el diagnóstico de un predio", icono: "portapapeles", ruta: "/visitas",
      permiso: "visitas.diagnosticar" },
    { texto: "Reasignar una visita", icono: "cambio", ruta: "/visitas", permiso: "visitas.programar" },
    { texto: "Visitas de verificación de beneficiarios", icono: "verificado", ruta: "/verificaciones",
      permiso: "cumplimiento.visitar" },
  ] },
  poligonos: { icono: "poligono", opciones: [
    { texto: "Consultar polígonos", icono: "ojo", ruta: "/poligonos" },
    { texto: "Capturar el polígono de un predio", icono: "pluma", ruta: "/poligonos", permiso: "poligonos.capturar" },
    { texto: "Validar un polígono levantado", icono: "verificado", ruta: "/poligonos", permiso: "poligonos.validar" },
  ] },
  dictamenes: { icono: "portapapeles", opciones: [
    { texto: "Ver la bandeja de dictámenes", icono: "bandeja", ruta: "/dictamenes" },
    { texto: "Emitir un dictamen técnico", icono: "pluma", ruta: "/dictamenes", permiso: "dictamenes.emitir" },
  ] },
  juridico: { icono: "balanza", opciones: [
    { texto: "Consultar dictámenes jurídicos", icono: "ojo", ruta: "/juridico" },
    { texto: "Emitir un dictamen jurídico", icono: "pluma", ruta: "/juridico", permiso: "juridico.dictaminar" },
  ] },
  priorizacion: { icono: "orden", opciones: [
    { texto: "Consultar puntajes", icono: "ojo", ruta: "/priorizacion" },
    { texto: "Generar la propuesta para el comité", icono: "grupo", ruta: "/priorizacion",
      permiso: "priorizacion.gestionar" },
  ] },
  comite: { icono: "grupo", opciones: [
    { texto: "Registrar acuerdos, votos y acta", icono: "pluma", ruta: "/comite" },
  ] },
  resultados: { icono: "trofeo", opciones: [
    { texto: "Publicar los listados autorizados", icono: "megafono", ruta: "/resultados" },
  ] },
  contratos: { icono: "pluma", opciones: [
    { texto: "Ver la bandeja de contratos", icono: "bandeja", ruta: "/contratos" },
    { texto: "Elaborar un contrato", icono: "mas", ruta: "/contratos", permiso: "contratos.elaborar" },
    { texto: "Liberar u observar un contrato", icono: "balanza", ruta: "/contratos", permiso: "contratos.revisar" },
    { texto: "Validar un contrato firmado", icono: "verificado", ruta: "/contratos",
      permiso: "contratos.validar_firma" },
  ] },
  apoyos: { icono: "calculadora", opciones: [
    { texto: "Calcular apoyo y ministraciones", icono: "calculadora", ruta: "/apoyos" },
  ] },
  pagos: { icono: "dinero", opciones: [
    { texto: "Consultar solicitudes y pagos", icono: "ojo", ruta: "/pagos" },
    { texto: "Solicitar el pago de una ministración", icono: "mas", ruta: "/pagos", permiso: "pagos.solicitar" },
    { texto: "Registrar un pago", icono: "dinero", ruta: "/pagos", permiso: "pagos.registrar" },
  ] },
  verificaciones: { icono: "verificado", opciones: [
    { texto: "Verificar beneficiarios y emitir la minuta", icono: "portapapeles", ruta: "/verificaciones" },
  ] },
  incidencias: { icono: "alerta", opciones: [
    { texto: "Consultar casos e incidencias", icono: "ojo", ruta: "/incumplimientos" },
    { texto: "Registrar una suspensión o baja", icono: "pluma", ruta: "/incumplimientos",
      permiso: "incidencias.registrar" },
  ] },
  sustituciones: { icono: "cambio", opciones: [
    { texto: "Ver bajas y lista de espera", icono: "ojo", ruta: "/sustituciones" },
    { texto: "Sustituir a un beneficiario", icono: "cambio", ruta: "/sustituciones",
      permiso: "sustituciones.aplicar" },
  ] },
  cierre: { icono: "candado", opciones: [
    { texto: "Consolidar y cerrar el ejercicio", icono: "candado", ruta: "/cierre" },
  ] },
  perfil: { icono: "persona", opciones: [
    { texto: "Ver mis datos y mi rol", icono: "persona", ruta: "/perfil" },
  ] },
};

function Contenido() {
  const { sesion, tiene } = useSesion();
  const { activas, pendientes, esNuevo, marcarVisto } = usePendientes();
  if (!sesion) return null;
  const porClave = new Map(sesion.bloques.map((bloque) => [bloque.clave, bloque]));
  // Un bloque nuevo sin sección asignada no debe desaparecer del inicio.
  const ubicados = new Set(SECCIONES.flatMap((seccion) => seccion.bloques));
  const sueltos = sesion.bloques.filter((bloque) => !ubicados.has(bloque.clave)).map((bloque) => bloque.clave);
  const secciones = [...SECCIONES, { titulo: "Otras opciones", bloques: sueltos }]
    .map((seccion) => ({ titulo: seccion.titulo, bloques: seccion.bloques.flatMap((c) => porClave.get(c) ?? []) }))
    .filter((seccion) => seccion.bloques.length > 0);

  const tarea = (p: Pendiente, i: number) => (
    <div className={i === 0 ? "inicio-tarea actual" : "inicio-tarea"}>
      <span className="inicio-orden">{i + 1}</span>
      <span className="inicio-texto"><strong>{p.titulo}</strong> · {p.detalle}</span>
      {esNuevo(p.clave) && <em className="inicio-nuevo">Nuevo</em>}
      <Link className="boton" href={p.ruta} onClick={() => marcarVisto(p.clave)}>Atender</Link>
    </div>
  );

  return (
    <>
      <h1>Hola, {sesion.nombre_completo}</h1>
      <p className="nota">Rol: {sesion.rol.nombre}{sesion.region ? ` · ${sesion.region.nombre}` : ""}</p>
      {activas && (
        <section className="inicio-pendientes" aria-labelledby="te-toca">
          <h2 id="te-toca"><Icono nombre="campana" />Te toca<Contador total={pendientes.length} /></h2>
          {pendientes.length === 0 ? <p className="nota">No tienes pendientes por ahora.</p> : (
            // Solo la primera queda a la vista; las siguientes se despliegan juntas, en el orden en que tocan.
            <>
              {tarea(pendientes[0], 0)}
              {pendientes.length > 1 && (
                <details>
                  <summary>Ver las siguientes ({pendientes.length - 1})</summary>
                  <ol>{pendientes.slice(1).map((p, i) => <li key={p.clave}>{tarea(p, i + 1)}</li>)}</ol>
                </details>
              )}
            </>
          )}
        </section>
      )}
      <p>Abre un botón para ver lo que puedes hacer en él.</p>
      {secciones.map((seccion) => (
        <section key={seccion.titulo} className="inicio-seccion">
          <h2>{seccion.titulo}</h2>
          <div className="inicio-botones">
            {seccion.bloques.map((bloque) => {
              const { icono, opciones } = BOTONES[bloque.clave]
                ?? { icono: "hoja" as const, opciones: [{ texto: "Abrir", icono: "ojo" as const, ruta: bloque.ruta }] };
              return (
                <details key={bloque.clave} className="inicio-boton">
                  <summary>
                    <span className="inicio-figura"><Icono nombre={icono} /></span>
                    <span className="inicio-rotulo">
                      <strong>{bloque.titulo}<Contador total={pendientes.filter((p) => p.bloque === bloque.clave).length} /></strong>
                      <span>{bloque.descripcion}</span>
                    </span>
                  </summary>
                  <ul>
                    {opciones.filter((o) => !o.permiso || tiene(o.permiso)).map((o) => (
                      <li key={o.texto}><Link href={o.ruta}><Icono nombre={o.icono} />{o.texto}</Link></li>
                    ))}
                  </ul>
                </details>
              );
            })}
          </div>
        </section>
      ))}
    </>
  );
}

export default function PaginaInicio() {
  return <ProtegidaPorSesion><Contenido /></ProtegidaPorSesion>;
}
