"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Icono, type NombreIcono } from "@/compartido/Icono";
import { Contador, usePendientes } from "@/compartido/Pendientes";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

/** Icono de cada opción del menú (clave que entrega la API): los mismos que usa «Mi inicio». */
const ICONOS: Record<string, NombreIcono> = {
  publicaciones: "megafono",
  mis_solicitudes: "hoja",
  mi_resultado: "trofeo",
  mis_pagos: "dinero",
  informe_final: "portapapeles",
  recepcion: "bandeja",
  plazos: "reloj",
  expedientes: "carpeta",
  expedientes_todos: "carpeta",
  visitas: "ubicacion",
  visitas_verificacion: "verificado",
  poligonos: "poligono",
  dictamenes: "portapapeles",
  juridico: "balanza",
  priorizacion: "orden",
  comite: "grupo",
  resultados: "trofeo",
  contratos: "pluma",
  apoyos: "calculadora",
  pagos: "dinero",
  verificaciones: "verificado",
  incidencias: "alerta",
  sustituciones: "cambio",
  cierre: "candado",
};

export function Encabezado() {
  const { sesion, cargando, salir } = useSesion();
  const router = useRouter();
  const ruta = usePathname();
  const { pendientes } = usePendientes();

  const opcion = (clave: string, destino: string, icono: NombreIcono, texto: string, total = 0) => {
    const actual = destino === "/" ? ruta === "/" : ruta === destino || ruta.startsWith(`${destino}/`);
    return (
      <Link key={clave} href={destino} className="nav-opcion" aria-current={actual ? "page" : undefined}>
        <Icono nombre={icono} />
        {texto}
        <Contador total={total} />
      </Link>
    );
  };

  return (
    <header className="encabezado">
      <div className="encabezado-barra">
        <Link href="/" className="marca">
          <span className="marca-logo"><Icono nombre="arbol" /></span>
          <strong>PROBOSQUE <span>Apoyos forestales</span></strong>
        </Link>
        <div className="sesion">
          {/* Acceso al módulo independiente de masa forestal (otro servidor, :4173): sin sesión, solo en el portal. */}
          {ruta === "/" && (
            <a className="boton secundario" href="http://127.0.0.1:4173/" target="_blank" rel="noopener noreferrer">
              <Icono nombre="arbol" />Masa forestal
            </a>
          )}
          {cargando ? null : sesion ? (
            <>
              <Link href="/perfil" className="sesion-persona" title={sesion.correo}>
                <span className="sesion-avatar"><Icono nombre="persona" /></span>
                <span><strong>{sesion.nombre_completo}</strong><em>{sesion.rol.nombre}</em></span>
              </Link>
              <button className="boton secundario" onClick={async () => { await salir(); router.push("/"); }}>
                <Icono nombre="salir" />Salir
              </button>
            </>
          ) : (
            <Link className="boton secundario" href="/ingresar"><Icono nombre="entrar" />Ingresar</Link>
          )}
        </div>
      </div>
      <nav aria-label="Menú principal">
        {sesion && opcion("inicio", "/inicio", "casa", "Mi inicio", pendientes.length)}
        {opcion("convocatorias", "/", "lupa", "Convocatorias")}
        {sesion?.menu.filter((o) => o.clave !== "inicio").map((o) => opcion(o.clave, o.ruta, ICONOS[o.clave] ?? "hoja",
          o.etiqueta, pendientes.filter((p) => p.ruta.startsWith(o.ruta)).length))}
      </nav>
    </header>
  );
}
