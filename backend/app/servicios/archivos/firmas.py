"""Firmas de muestra para los documentos que genera el sistema (pedido del profesor, 2026-12-14).

Se dibuja el nombre de quien interviene con letra manuscrita. **No es una firma electrónica** ni tiene
validez: cada documento la rotula como «Firma de muestra».
"""
import re
import zlib
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

FUENTE = "/usr/share/fonts/opentype/dancingscript/DancingScript-Regular.otf"
ROTULO = "Firma de muestra"


def _dibujo(nombre: str) -> Image.Image:
    texto = re.sub(r"\s*\(.*?\)", "", nombre).strip() or "Firma"
    fuente = ImageFont.truetype(FUENTE, 64)
    ancho = int(fuente.getlength(texto)) + 60
    imagen = Image.new("L", (ancho, 110), 255)
    lapiz = ImageDraw.Draw(imagen)
    lapiz.text((30, 6), texto, font=fuente, fill=40)
    lapiz.arc((10, 40, ancho - 10, 96), 15, 165, fill=40, width=2)  # rúbrica
    return imagen


def png(nombre: str) -> BytesIO:
    salida = BytesIO()
    _dibujo(nombre).save(salida, "PNG")
    salida.seek(0)
    return salida


def medidas(nombre: str, ancho_maximo: float, alto: float = 32) -> tuple[float, float]:
    """Ancho y alto en puntos para colocar la firma sin deformarla."""
    imagen = _dibujo(nombre)
    ancho = alto * imagen.width / imagen.height
    return (ancho, alto) if ancho <= ancho_maximo else (ancho_maximo, ancho_maximo * imagen.height / imagen.width)


def objeto_pdf(nombre: str) -> bytes:
    """La firma como imagen XObject de PDF."""
    imagen = _dibujo(nombre)
    datos = zlib.compress(imagen.tobytes())
    return (f"<< /Type /XObject /Subtype /Image /Width {imagen.width} /Height {imagen.height} "
            f"/ColorSpace /DeviceGray /BitsPerComponent 8 /Filter /FlateDecode /Length {len(datos)} >>\nstream\n"
            .encode("ascii") + datos + b"\nendstream")
