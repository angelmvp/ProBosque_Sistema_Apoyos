"use client";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { api } from "@/compartido/api";
import { CampoMonto } from "@/compartido/CampoMonto";
import { VisorPdf } from "@/compartido/VisorPdf";
import type { ProgramaPortal, PublicacionAdmin } from "@/compartido/tipos";

const ETIQUETAS: Record<string, string> = {
  convocatoria: "Convocatoria", reglas_operacion: "Reglas de operación", formato: "Formato", anexo: "Anexo", otro: "",
};
const esPdf = (nombre: string) => nombre.toLowerCase().endsWith(".pdf");
type Pendiente = { archivo: File; tipo: string; etiqueta: string };

/** HU-03: alta y edición (solo borradores) de una publicación con múltiples archivos, con vista previa del PDF. */
export function FormularioPublicacion({ existente }: { existente?: PublicacionAdmin }) {
  const router = useRouter();
  const [publicacion, setPublicacion] = useState(existente);
  const [programas, setProgramas] = useState<ProgramaPortal[]>([]);
  const [programa, setPrograma] = useState(existente?.programa_clave ?? "");
  const [titulo, setTitulo] = useState(existente?.titulo ?? "");
  const [inicio, setInicio] = useState(existente?.vigencia_inicio ?? "");
  const [fin, setFin] = useState(existente?.vigencia_fin ?? "");
  const [presupuesto, setPresupuesto] = useState(existente?.presupuesto_total ?? "");
  const [tarifa, setTarifa] = useState(existente?.tarifa_por_ha ?? "");
  const [archivos, setArchivos] = useState<Pendiente[]>([]);
  // Archivo que se ve en el visor: uno ya guardado (por id) o uno elegido que aún no se guarda.
  const [elegido, setElegido] = useState<number | File | null>(null);
  const [urlLocal, setUrlLocal] = useState("");
  const [aviso, setAviso] = useState("");
  const [error, setError] = useState("");
  const [enviando, setEnviando] = useState(false);

  useEffect(() => { api.obtener<ProgramaPortal[]>("/api/publico/programas").then(setProgramas).catch(() => {}); }, []);

  const guardados = publicacion?.archivos ?? [];
  const local = elegido instanceof File && archivos.some((item) => item.archivo === elegido) ? elegido : null;
  const guardado = local ? undefined : guardados.find((item) => item.id === elegido) ?? guardados.find((item) => item.extension === ".pdf");
  useEffect(() => {
    if (!local) return;
    const url = URL.createObjectURL(local);
    setUrlLocal(url);
    return () => URL.revokeObjectURL(url);
  }, [local]);

  /** Los archivos elegidos se suman a la lista; no reemplazan a los anteriores. */
  function agregar(nuevos: File[]) {
    const tipos = [...guardados, ...archivos].map((item) => item.tipo as string);
    const agregados = nuevos.map((archivo) => {
      const tipo = /regla/i.test(archivo.name) && !tipos.includes("reglas_operacion") ? "reglas_operacion"
        : !tipos.includes("convocatoria") ? "convocatoria"
          : !tipos.includes("reglas_operacion") ? "reglas_operacion" : "anexo";
      tipos.push(tipo);
      return { archivo, tipo, etiqueta: ETIQUETAS[tipo] };
    });
    setArchivos((actual) => [...actual, ...agregados]);
    const previo = agregados.filter((item) => esPdf(item.archivo.name)).pop();
    if (previo) setElegido(previo.archivo);
    setAviso("");
  }

  /** Cambia un archivo ya guardado sin recargar la página (no se pierde lo capturado). */
  async function cambiarGuardado(cambio: () => Promise<unknown>) {
    setError("");
    try {
      await cambio();
      setPublicacion(await api.obtener<PublicacionAdmin>(`/api/publicaciones/${publicacion!.id}`));
    } catch (e) { setError((e as Error).message); }
  }

  async function enviar(accion: "borrador" | "publicar") {
    setError(""); setAviso("");
    const tieneConvocatoriaNueva = archivos.some((item) => item.tipo === "convocatoria");
    const tieneConvocatoriaExistente = guardados.some((item) => item.tipo === "convocatoria");
    if (accion === "publicar" && !tieneConvocatoriaNueva && !tieneConvocatoriaExistente) {
      setError("Para publicar necesitas adjuntar al menos un archivo de tipo convocatoria."); return;
    }
    if (archivos.some((item) => item.tipo === "otro" && !item.etiqueta.trim())) {
      setError("La etiqueta es obligatoria para archivos de tipo otro."); return;
    }
    if (accion === "publicar" && !window.confirm("Una vez publicada, la convocatoria no se puede modificar ni despublicar. ¿Publicar?")) return;
    const datos = new FormData();
    datos.set("programa", programa); datos.set("titulo", titulo);
    datos.set("vigencia_inicio", inicio); datos.set("vigencia_fin", fin); datos.set("accion", accion);
    // Datos para priorizar (HU-14): si van vacíos no se envían.
    if (presupuesto.trim()) datos.set("presupuesto_total", presupuesto.trim());
    if (tarifa.trim()) datos.set("tarifa_por_ha", tarifa.trim());
    archivos.forEach((item, indice) => {
      datos.append("archivos", item.archivo);
      datos.append("tipos", item.tipo);
      datos.append("etiquetas", item.etiqueta.trim() || item.tipo);
    });
    setEnviando(true);
    try {
      const respuesta = await api.enviarFormulario<PublicacionAdmin>(publicacion ? `/api/publicaciones/${publicacion.id}` : "/api/publicaciones", datos, publicacion ? "PUT" : "POST");
      if (accion === "publicar") { router.push("/admin/publicaciones"); return; }
      // Al guardar el borrador se sigue en la pantalla para agregar o revisar más archivos.
      setPublicacion(respuesta); setArchivos([]); setElegido(null);
      setAviso("Borrador guardado.");
      window.history.replaceState(null, "", `/admin/publicaciones/${respuesta.id}`);
    } catch (e) { setError((e as Error).message); } finally { setEnviando(false); }
  }

  return (
    <div className="publicacion-columnas publicacion-ancha">
    <form className="formulario" onSubmit={(e: FormEvent) => { e.preventDefault(); void enviar("borrador"); }}>
      {error && <div className="error" role="alert">{error}</div>}
      <label className="campo">Programa
        <select required value={programa} onChange={(e) => setPrograma(e.target.value)}>
          <option value="">Selecciona…</option>
          {programas.map((p) => <option key={p.clave} value={p.clave}>{p.nombre}</option>)}
        </select>
      </label>
      <label className="campo">Título<input required maxLength={200} value={titulo} onChange={(e) => setTitulo(e.target.value)} /></label>
      <label className="campo">Vigencia: inicio<input type="date" required value={inicio} onChange={(e) => setInicio(e.target.value)} /></label>
      <label className="campo">Vigencia: fin<input type="date" required value={fin} onChange={(e) => setFin(e.target.value)} /></label>
      <fieldset>
        <legend>Datos para priorizar los apoyos</legend>
        <label className="campo">Presupuesto total (MXN)
          <CampoMonto valor={presupuesto} alCambiar={setPresupuesto} /></label>
        <label className="campo">Tarifa por hectárea (MXN)
          <CampoMonto valor={tarifa} alCambiar={setTarifa} /></label>
        <p className="nota">{["servicios_ambientales_hidrologicos", "manejo_forestal_sustentable"].includes(programa)
          ? "Este programa solo necesita el presupuesto para priorizar: la tarifa no aplica."
          : "Sin estos dos datos la convocatoria no se puede priorizar."}</p>
      </fieldset>
      {guardados.length ? (
        <fieldset>
          <legend>Archivos guardados</legend>
          {guardados.map((item) => (
            <div className="fila-archivo" key={`${item.id}-${item.tipo}-${item.etiqueta}`}>
              <span>{item.nombre_original}</span>
              <select value={item.tipo} aria-label={`Tipo de ${item.nombre_original}`}
                onChange={(e) => {
                  const datos = new FormData();
                  datos.set("tipo", e.target.value);
                  datos.set("etiqueta", ETIQUETAS[e.target.value] || "Otro");
                  void cambiarGuardado(() => api.enviarFormulario(`/api/publicaciones/${publicacion!.id}/archivos/${item.id}`, datos, "PATCH"));
                }}>
                <option value="convocatoria">Convocatoria</option>
                <option value="reglas_operacion">Reglas de operación</option>
                <option value="formato">Formato</option>
                <option value="anexo">Anexo</option>
                <option value="otro">Otro</option>
              </select>
              <input defaultValue={item.etiqueta} aria-label={`Etiqueta de ${item.nombre_original}`}
                onBlur={(e) => {
                  if (e.target.value === item.etiqueta) return;
                  const datos = new FormData();
                  datos.set("tipo", item.tipo);
                  datos.set("etiqueta", e.target.value);
                  void cambiarGuardado(() => api.enviarFormulario(`/api/publicaciones/${publicacion!.id}/archivos/${item.id}`, datos, "PATCH"));
                }} />
              <span className="acciones">
                {item.extension === ".pdf" && <button type="button" className="boton secundario" onClick={() => setElegido(item.id)}>Ver</button>}
                <button type="button" className="boton peligro"
                  onClick={() => void cambiarGuardado(() => api.accion(`/api/publicaciones/${publicacion!.id}/archivos/${item.id}`, "DELETE"))}>Quitar</button>
              </span>
            </div>
          ))}
        </fieldset>
      ) : null}
      <fieldset>
        <legend>Agregar archivos</legend>
        <label className="campo">Seleccionar uno o varios archivos
          <input
            type="file"
            accept=".pdf,.docx,.xlsx,application/pdf"
            multiple
            onChange={(e) => {
              agregar(Array.from(e.target.files ?? []));
              e.target.value = "";
            }}
          />
        </label>
        {archivos.map((item, indice) => (
          <div className="fila-archivo" key={`${item.archivo.name}-${indice}`}>
            <span>{item.archivo.name} <em className="nota">(sin guardar)</em></span>
            <select value={item.tipo} onChange={(e) => setArchivos((actual) => actual.map((v, i) =>
              i === indice ? { ...v, tipo: e.target.value, etiqueta: e.target.value === "otro" ? "" : {
                convocatoria: "Convocatoria",
                reglas_operacion: "Reglas de operación",
                formato: "Formato",
                anexo: "Anexo",
              }[e.target.value] ?? "Otro" } : v))}>
              <option value="convocatoria">Convocatoria</option>
              <option value="reglas_operacion">Reglas de operación</option>
              <option value="formato">Formato</option>
              <option value="anexo">Anexo</option>
              <option value="otro">Otro</option>
            </select>
            <input
              value={item.etiqueta}
              placeholder="Etiqueta visible"
              onChange={(e) => setArchivos((actual) => actual.map((v, i) =>
                i === indice ? { ...v, etiqueta: e.target.value } : v))}
            />
            <span className="acciones">
              {esPdf(item.archivo.name) && <button type="button" className="boton secundario" onClick={() => setElegido(item.archivo)}>Ver</button>}
              <button type="button" className="boton peligro"
                onClick={() => setArchivos((actual) => actual.filter((_, i) => i !== indice))}>Quitar</button>
            </span>
          </div>
        ))}
      </fieldset>
      {aviso && <div className="aviso" role="status">{aviso}</div>}
      <div className="acciones">
        <button className="boton secundario" disabled={enviando}>Guardar borrador</button>
        <button type="button" className="boton" disabled={enviando} onClick={() => void enviar("publicar")}>Publicar</button>
      </div>
    </form>
    <aside className="publicacion-visor">
      <h2>Vista previa</h2>
      {local && urlLocal ? <VisorPdf key={urlLocal} ruta={urlLocal} titulo={local.name} nombreDescarga={local.name} />
        : guardado?.extension === ".pdf" ? <VisorPdf key={guardado.url} ruta={guardado.url} titulo={guardado.nombre_original} nombreDescarga={guardado.nombre_original} />
          : <p className="nota">Selecciona un archivo PDF para verlo aquí.</p>}
    </aside>
    </div>
  );
}
