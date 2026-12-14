"""Convierte a PDF los formatos llenos (.docx) con LibreOffice, para conservar el diseño oficial."""
import subprocess
import tempfile
from pathlib import Path

from app.nucleo.excepciones import DatosInvalidos


def docx_a_pdf(contenido: bytes) -> bytes:
    with tempfile.TemporaryDirectory() as carpeta:
        origen = Path(carpeta) / "formato.docx"
        origen.write_bytes(contenido)
        # Perfil propio por conversión: así dos descargas a la vez no se estorban.
        orden = ["soffice", f"-env:UserInstallation=file://{carpeta}/perfil", "--headless",
                 "--convert-to", "pdf", "--outdir", carpeta, str(origen)]
        try:
            subprocess.run(orden, check=True, capture_output=True, timeout=90)
            return origen.with_suffix(".pdf").read_bytes()
        except (OSError, subprocess.SubprocessError) as error:
            raise DatosInvalidos("No se pudo generar el PDF. Descarga el formato en Word.") from error
