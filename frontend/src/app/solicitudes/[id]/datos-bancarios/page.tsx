"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { FormEvent, useEffect, useState } from "react";
import { api, ErrorApi } from "@/compartido/api";
import { ProtegidaPorSesion } from "@/compartido/ProtegidaPorSesion";

type Estado = { contrato_firmado: boolean; editable: boolean; bancos: { clave: string; nombre: string }[];
  cuenta: { titular: string; banco: string; clabe: string; tiene_caratula: boolean } | null };

// Mockup HU-19: titular, banco, CLABE (18 dígitos), estado de cuenta o carátula y «Guardar datos bancarios».
function Contenido() {
  const { id } = useParams<{ id: string }>();
  const [estado, setEstado] = useState<Estado | null>(null);
  const [errores, setErrores] = useState<Record<string, string>>({});
  const [mensaje, setMensaje] = useState("");
  const cargar = () => api.obtener<Estado>(`/api/contratos/mio/${id}/datos-bancarios`).then(setEstado).catch((e) => setMensaje(e.message));
  useEffect(() => { void cargar(); }, [id]);
  async function guardar(evento: FormEvent<HTMLFormElement>) {
    evento.preventDefault();
    const formulario = evento.currentTarget;
    const datos = new FormData(formulario);
    if (!(datos.get("caratula") as File | null)?.size) datos.delete("caratula");
    setErrores({}); setMensaje("");
    try {
      setEstado(await api.enviarFormulario<Estado>(`/api/contratos/mio/${id}/datos-bancarios`, datos, "PUT"));
      formulario.reset();
      setMensaje("Datos bancarios guardados.");
    } catch (e) {
      if (e instanceof ErrorApi && e.campos.length) setErrores(Object.fromEntries(e.campos.map((c) => [c.campo, c.mensaje])));
      setMensaje((e as Error).message);
    }
  }
  if (!estado) return <div className="sprint2-page"><Link href="/solicitudes">← Mis solicitudes</Link><p>{mensaje || "Cargando…"}</p></div>;
  const cuenta = estado.cuenta;
  return <div className="sprint2-page">
    <Link href="/solicitudes">← Mis solicitudes</Link>
    <p className="eyebrow">HU-19 · Persona beneficiaria</p>
    <h1>Datos bancarios para recibir el apoyo</h1>
    {mensaje && <p className={`s2-mensaje${Object.keys(errores).length ? " error" : ""}`} role="status">{mensaje}</p>}
    {!estado.contrato_firmado && <p className="nota">Podrás registrar tus datos bancarios cuando tu contrato esté firmado y validado.</p>}
    {cuenta && <section className="tarjeta"><h2>Datos registrados</h2>
      <p>Titular: <strong>{cuenta.titular}</strong> · Banco: <strong>{cuenta.banco}</strong> · CLABE: <strong>{cuenta.clabe}</strong>
        {cuenta.tiene_caratula && " · Carátula adjunta"}</p>
      {!estado.editable && <p className="nota">Ya no se pueden modificar: existe un pago por depósito o tu apoyo ya no admite cambios.</p>}</section>}
    {estado.contrato_firmado && estado.editable && <form className="tarjeta formulario" onSubmit={guardar} noValidate>
      <label className="s2-campo">Titular de la cuenta<input name="titular" type="text" placeholder="Ej. Juan Pérez García" defaultValue={cuenta?.titular ?? ""} aria-invalid={!!errores.titular} />
        {errores.titular && <span className="s2-error-campo">{errores.titular}</span>}</label>
      <label className="s2-campo">Banco<select name="banco" defaultValue={cuenta?.banco ?? ""} aria-invalid={!!errores.banco}>
          <option value="" disabled>Elige el banco</option>
          {estado.bancos.map((b) => <option key={b.clave} value={b.nombre}>{b.nombre}</option>)}
        </select>
        {errores.banco && <span className="s2-error-campo">{errores.banco}</span>}</label>
      <label className="s2-campo">CLABE interbancaria (18 dígitos)<input name="clabe" type="text" placeholder="Ej. 0121800012345678XX" inputMode="numeric" maxLength={18} autoComplete="off" aria-invalid={!!errores.clabe} />
        {errores.clabe && <span className="s2-error-campo">{errores.clabe}</span>}</label>
      <label className="s2-campo">Estado de cuenta o carátula bancaria<input name="caratula" type="file" accept="application/pdf,image/png,image/jpeg" /></label>
      <div className="acciones"><button className="s2-boton primario" type="submit">Guardar datos bancarios</button></div>
    </form>}
    <p className="nota">El titular debe coincidir con el beneficiario del convenio. Esa regla está por confirmar.</p>
  </div>;
}
export default function PaginaDatosBancarios() { return <ProtegidaPorSesion permiso="solicitudes.gestionar_propias"><Contenido /></ProtegidaPorSesion>; }
