"""PDF sencillo de una página (Helvetica) para acuses y documentos de prueba. Sin dependencias."""
import textwrap


def _literal(texto: str) -> bytes:
    contenido = texto.encode("cp1252", "replace")
    contenido = contenido.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return b"(" + contenido + b")"


def construir_pdf(lineas: list[str]) -> bytes:
    envueltas = [fragmento for linea in lineas for fragmento in (textwrap.wrap(linea, width=95) or [""])]
    comandos = [b"BT /F1 10 Tf 42 752 Td 13 TL"]
    for indice, linea in enumerate(envueltas):
        if indice:
            comandos.append(b"T*")
        comandos.append(_literal(linea) + b" Tj")
    comandos.append(b"ET")
    cuerpo = b"\n".join(comandos)
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 1 /Kids [3 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        f"<< /Length {len(cuerpo)} >>\nstream\n".encode("ascii") + cuerpo + b"\nendstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = []
    for numero, objeto in enumerate(objetos, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{numero} 0 obj\n".encode("ascii"))
        pdf.extend(objeto)
        pdf.extend(b"\nendobj\n")
    inicio_xref = len(pdf)
    pdf.extend(f"xref\n0 {len(objetos) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for offset in offsets:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\n"
        f"startxref\n{inicio_xref}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)
