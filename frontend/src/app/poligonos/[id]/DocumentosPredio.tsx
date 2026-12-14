"use client";

// HU-10.5 (corrección del profesor, 2026-12-14): datos registrados en la solicitud y visor de la identificación y
// los documentos del predio, para validar el polígono. Mismo acomodo que los documentos del dictamen jurídico (HU12).
import { useState } from "react";
import { VisorPdf } from "@/compartido/VisorPdf";

export type Registro = { solicitante: string; curp: string; identificacion: string; telefono: string; correo: string;
  domicilio: string; predio: string; ubicacion_predio: string };
export type DocumentoPredio = { clave: string; numero: number | null; nombre: string; archivo_nombre: string | null;
  url_archivo: string | null };

const CAMPOS: [keyof Registro, string][] = [
  ["solicitante", "Solicitante"], ["curp", "CURP"], ["identificacion", "Identificación"], ["telefono", "Teléfono"],
  ["correo", "Correo"], ["domicilio", "Domicilio"], ["predio", "Predio"], ["ubicacion_predio", "Ubicación del predio"],
];

const nombreDoc = (doc: DocumentoPredio) => `${doc.numero ? `${doc.numero}. ` : ""}${doc.nombre}`;

export default function DocumentosPredio({ registro, documentos }: { registro: Registro; documentos: DocumentoPredio[] }) {
  const [visto, setVisto] = useState(documentos.find((d) => d.url_archivo)?.clave ?? null);
  const actual = documentos.find((d) => d.clave === visto) ?? null;
  const imagen = /\.(jpe?g|png)$/i.test(actual?.archivo_nombre ?? "");

  return <section className="tarjeta s2-dictamen-seccion"><h2>Datos y documentos de la solicitud</h2>
    <div className="s2-dictamen-comparacion">
      <div>
        <dl className="s2-datos-acuse">
          {CAMPOS.map(([c, t]) => <div key={c}><dt>{t}</dt><dd>{registro[c] || "—"}</dd></div>)}
        </dl>
        <h3>Identificación y documentos del predio</h3>
        {documentos.map((doc) => doc.url_archivo
          ? <button type="button" key={doc.clave} onClick={() => setVisto(doc.clave)}
              className={`s2-documento-revision s2-documento-clic${visto === doc.clave ? " activo" : ""}`}>
              <div><strong>{nombreDoc(doc)}</strong><p>{doc.archivo_nombre}</p></div>
              <span className="s2-enlace">Ver en el visor</span>
            </button>
          : <div key={doc.clave} className="s2-documento-revision">
              <div><strong>{nombreDoc(doc)}</strong><p>Sin archivo</p></div>
              <span className="s2-etiqueta s2-error">Falta documento</span>
            </div>)}
        {!documentos.length && <p className="s2-nota">La solicitud no tiene documentos del predio.</p>}
      </div>
      <div>
        {!actual?.url_archivo ? <p className="s2-nota">Elige un documento para verlo aquí.</p>
          : imagen
            // eslint-disable-next-line @next/next/no-img-element
            ? <img className="s2-visor-imagen" src={actual.url_archivo} alt={actual.nombre} />
            : <VisorPdf key={actual.clave} ruta={actual.url_archivo} titulo={actual.nombre}
                nombreDescarga={actual.archivo_nombre ?? `${actual.clave}.pdf`} />}
      </div>
    </div>
  </section>;
}
