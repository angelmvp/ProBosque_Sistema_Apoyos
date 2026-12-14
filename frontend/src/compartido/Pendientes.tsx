"use client";
import { usePathname } from "next/navigation";
import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api } from "@/compartido/api";
import { useSesion } from "@/modulos/acceso/ContextoSesion";

/** Notificaciones en la interfaz: lo que le toca hacer a quien tiene la sesión (flag NOTIFICACIONES_ACTIVAS).
 *  Se consultan al cambiar de pantalla, al volver a la pestaña y cada minuto. «Nuevo» es lo que todavía no se
 *  ha abierto desde «Mi inicio» en este navegador. */
export type Pendiente = { clave: string; bloque: string; ruta: string; titulo: string; detalle: string };

interface Valor {
  activas: boolean;
  pendientes: Pendiente[];
  esNuevo: (clave: string) => boolean;
  marcarVisto: (clave: string) => void;
}

const Contexto = createContext<Valor>({ activas: false, pendientes: [], esNuevo: () => false, marcarVisto: () => {} });
const CADA_MS = 60_000;

export function ProveedorPendientes({ children }: { children: ReactNode }) {
  const { sesion } = useSesion();
  const ruta = usePathname();
  const correo = sesion?.correo ?? "";
  const llave = `pendientes-vistos:${correo}`;
  const [datos, setDatos] = useState({ correo: "", activas: false, pendientes: [] as Pendiente[] });
  const [vistos, setVistos] = useState<string[]>([]);

  useEffect(() => {
    if (!correo) return;
    try { setVistos(JSON.parse(localStorage.getItem(llave) ?? "[]")); } catch { setVistos([]); }
    let vigente = true;
    const cargar = () => api.obtener<{ activas: boolean; pendientes: Pendiente[] }>("/api/auth/pendientes")
      .then((r) => { if (vigente) setDatos({ correo, ...r }); })
      .catch(() => {}); // Un aviso que no llega no debe estorbar la pantalla.
    void cargar();
    const reloj = setInterval(cargar, CADA_MS);
    window.addEventListener("focus", cargar);
    return () => { vigente = false; clearInterval(reloj); window.removeEventListener("focus", cargar); };
  }, [correo, llave, ruta]);

  const marcarVisto = (clave: string) => {
    if (vistos.includes(clave)) return;
    const nuevos = [...vistos, clave];
    setVistos(nuevos);
    localStorage.setItem(llave, JSON.stringify(nuevos));
  };
  // Al cambiar de cuenta no se muestran los pendientes de la anterior.
  const propios = !!correo && datos.correo === correo;
  return (
    <Contexto.Provider value={{ activas: propios && datos.activas, pendientes: propios ? datos.pendientes : [],
      esNuevo: (clave) => !vistos.includes(clave), marcarVisto }}>
      {children}
    </Contexto.Provider>
  );
}

export const usePendientes = () => useContext(Contexto);

/** Globo con el número de pendientes; no se muestra en cero. */
export function Contador({ total }: { total: number }) {
  return total ? <span className="contador" aria-label={`${total} pendientes`}>{total}</span> : null;
}
