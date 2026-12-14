"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Contador, usePendientes } from "@/compartido/Pendientes";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

export function Encabezado() {
  const { sesion, cargando, salir } = useSesion();
  const router = useRouter();
  const ruta = usePathname();
  const { pendientes } = usePendientes();
  return (
    <header className="encabezado">
      <Link href="/" className="marca">PROBOSQUE <span>Apoyos forestales</span></Link>
      {/* Acceso al módulo independiente de masa forestal (otro servidor, :4173): sin sesión, solo en el portal. */}
      {ruta === "/" && (
        <a className="boton secundario" href="http://127.0.0.1:4173/" target="_blank" rel="noopener noreferrer">Masa forestal</a>
      )}
      <nav>
        <Link href="/">Convocatorias</Link>
        {sesion?.menu.filter((o) => o.clave !== "inicio").map((o) => (
          <Link key={o.clave} href={o.ruta}>
            {o.etiqueta}<Contador total={pendientes.filter((p) => p.ruta.startsWith(o.ruta)).length} />
          </Link>
        ))}
        {sesion && <Link href="/inicio">Mi inicio<Contador total={pendientes.length} /></Link>}
      </nav>
      <div className="sesion">
        {cargando ? null : sesion ? (
          <>
            <Link href="/perfil" title={sesion.correo}>
              {sesion.nombre_completo} · <em>{sesion.rol.nombre}</em>
            </Link>
            <button className="boton secundario" onClick={async () => { await salir(); router.push("/"); }}>Salir</button>
          </>
        ) : (
          <Link className="boton" href="/ingresar">Ingresar</Link>
        )}
      </div>
    </header>
  );
}
