"""PDF sencillo (Helvetica, las páginas que haga falta) para acuses y documentos de prueba. Sin dependencias."""
import textwrap

from app.servicios.archivos import firmas as muestras


def _literal(texto: str) -> bytes:
    contenido = texto.encode("cp1252", "replace")
    contenido = contenido.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    return b"(" + contenido + b")"


def _bloque_firmas(firmas: list[tuple[str, str]], y: float) -> list[bytes]:
    """Firmas en dos columnas bajo el texto: (nombre, cargo) de quien interviene en el paso."""
    ops = []
    for n, (nombre, cargo) in enumerate(firmas):
        x, base = 42 + (n % 2) * 270, y - 78 * (n // 2)
        ancho, alto = muestras.medidas(nombre, 210)
        ops.append(f"q {ancho:.1f} 0 0 {alto:.1f} {x + 10:.1f} {base - 34:.1f} cm /Im{n} Do Q".encode("ascii"))
        ops.append(f"0.6 w {x} {base - 36} m {x + 230} {base - 36} l S".encode("ascii"))
        for desplazamiento, texto in ((47, nombre), (58, cargo), (68, muestras.ROTULO)):
            ops.append(f"BT /F1 8 Tf {x} {base - desplazamiento} Td ".encode("ascii") + _literal(texto) + b" Tj ET")
    return ops


RENGLONES_POR_PAGINA = 54


def construir_pdf(lineas: list[str], firmas: list[tuple[str, str]] | None = None) -> bytes:
    envueltas = [fragmento for linea in lineas for fragmento in (textwrap.wrap(linea, width=95) or [""])]
    firmas = [(nombre, cargo) for nombre, cargo in firmas or [] if nombre]
    paginas = [envueltas[i:i + RENGLONES_POR_PAGINA]
               for i in range(0, len(envueltas), RENGLONES_POR_PAGINA)] or [[]]
    # Si las firmas no caben bajo el último texto, pasan a una hoja nueva.
    if firmas and 752 - 13 * len(paginas[-1]) - 16 - 78 * ((len(firmas) + 1) // 2) < 20:
        paginas.append([])
    imagenes = "".join(f"/Im{n} {4 + n} 0 R " for n in range(len(firmas)))
    primera = 4 + len(firmas)  # objetos: catálogo, páginas, fuente, firmas y, por hoja, página y contenido
    hijos = " ".join(f"{primera + 2 * i} 0 R" for i in range(len(paginas)))
    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Count {len(paginas)} /Kids [{hijos}] >>".encode("ascii"),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        *[muestras.objeto_pdf(nombre) for nombre, _cargo in firmas],
    ]
    for indice_hoja, renglones in enumerate(paginas):
        comandos = [b"BT /F1 10 Tf 42 752 Td 13 TL"]
        for indice, linea in enumerate(renglones):
            if indice:
                comandos.append(b"T*")
            comandos.append(_literal(linea) + b" Tj")
        comandos.append(b"ET")
        if indice_hoja == len(paginas) - 1:
            comandos += _bloque_firmas(firmas, 752 - 13 * len(renglones) - 16)
        cuerpo = b"\n".join(comandos)
        objetos.append(
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] " +
            f"/Resources << /Font << /F1 3 0 R >> /XObject << {imagenes}>> >> "
            f"/Contents {primera + 2 * indice_hoja + 1} 0 R >>".encode("ascii"))
        objetos.append(f"<< /Length {len(cuerpo)} >>\nstream\n".encode("ascii") + cuerpo + b"\nendstream")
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
