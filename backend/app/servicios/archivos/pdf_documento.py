"""PDF con el formato de los listados oficiales de PROBOSQUE (p. ej. «Solicitudes aprobadas Procarbono 2017»):
hoja carta horizontal, título centrado en negritas, tablas con todas las celdas enmarcadas en negro, encabezados
y datos en mayúsculas, renglón de total con solo las sumas enmarcadas y número de página abajo a la derecha.
Varias páginas, Helvetica, sin dependencias. Lo usa el acta del comité (HU-15) y sirve para los listados (HU-16).
"""
from dataclasses import dataclass, field

from app.servicios.archivos import firmas as muestras

ANCHO, ALTO = 792.0, 612.0           # carta horizontal
MARGEN = 40.0
ABAJO = 50.0
TAM_DATO = 7.5
TAM_CABECERA = 7.0
INTERLINEA = 9.0

# Anchos de Helvetica (milésimas del tamaño); lo que no está se estima.
_ANCHOS = {" ": 278, ",": 278, ".": 278, ":": 278, ";": 278, "-": 333, "·": 278, "$": 556, "%": 889,
           "(": 333, ")": 333, "/": 278, "#": 556, "I": 278, "J": 500, "M": 833, "W": 944, "Ñ": 722,
           "i": 222, "l": 222, "j": 222, "t": 278, "f": 278, "r": 333, "m": 833, "w": 722}


def ancho_texto(texto: str, tamano: float, negrita: bool = False) -> float:
    total = 0
    for c in texto:
        if c.isdigit():
            total += 556
        elif c in _ANCHOS:
            total += _ANCHOS[c] + (30 if negrita and c.isupper() else 0)
        elif c.isupper():
            total += 722 if negrita else 680
        else:
            total += 556 if negrita else 520
    return total * tamano / 1000


def _envolver(texto: str, ancho: float, tamano: float, negrita: bool = False) -> list[str]:
    lineas: list[str] = []
    for parrafo in (texto or "").split("\n"):
        actual = ""
        for palabra in parrafo.split(" "):
            prueba = f"{actual} {palabra}".strip()
            if ancho_texto(prueba, tamano, negrita) <= ancho or not actual:
                actual = prueba
            else:
                lineas.append(actual)
                actual = palabra
        lineas.append(actual)
    return lineas or [""]


def _literal(texto: str) -> str:
    contenido = texto.encode("cp1252", "replace").decode("latin-1")
    return "(" + contenido.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"


@dataclass
class Columna:
    titulo: str
    ancho: float                      # proporción del ancho útil
    alineacion: str = "izquierda"     # izquierda, centro o derecha


@dataclass
class DocumentoPdf:
    pie: str = ""                     # texto pequeño abajo a la izquierda (opcional)
    vertical: bool = False            # carta vertical (contratos); por omisión horizontal (listados)
    margen: float = MARGEN
    _paginas: list[list[str]] = field(default_factory=list)
    _y: float = 0.0
    _firmantes: list[str] = field(default_factory=list)

    @property
    def ancho(self) -> float:
        return ALTO if self.vertical else ANCHO

    @property
    def alto(self) -> float:
        return ANCHO if self.vertical else ALTO

    # ---- primitivas ----
    def _ops(self) -> list[str]:
        return self._paginas[-1]

    def _texto(self, x: float, y: float, texto: str, tamano: float, negrita: bool = False) -> None:
        self._ops().append(f"BT /{'F2' if negrita else 'F1'} {tamano} Tf {x:.2f} {y:.2f} Td {_literal(texto)} Tj ET")

    def _texto_alineado(self, x: float, ancho: float, y: float, texto: str, alineacion: str, tamano: float,
                        negrita: bool = False) -> None:
        w = ancho_texto(texto, tamano, negrita)
        if alineacion == "derecha":
            x = x + ancho - w
        elif alineacion == "centro":
            x = x + (ancho - w) / 2
        self._texto(x, y, texto, tamano, negrita)

    def _caja(self, x: float, y: float, w: float, h: float) -> None:
        self._ops().append(f"0 0 0 RG 0.6 w {x:.2f} {y:.2f} {w:.2f} {h:.2f} re S")

    # ---- páginas ----
    def _nueva_pagina(self) -> None:
        self._paginas.append(["0 0 0 rg"])
        self._y = self.alto - 42.0

    def _espacio(self, alto: float) -> None:
        if not self._paginas or self._y - alto < ABAJO:
            self._nueva_pagina()

    # ---- bloques ----
    def titulo(self, texto: str, tamano: float = 10) -> None:
        """Título centrado en negritas y mayúsculas, como el de los listados."""
        self._espacio(tamano + 40)
        self._y -= tamano
        self._texto_alineado(self.margen, self.ancho - 2 * self.margen, self._y, texto.upper(), "centro", tamano, True)
        self._y -= 12

    def parrafo(self, texto: str, tamano: float = 8, alineacion: str = "izquierda") -> None:
        for linea in _envolver(texto, self.ancho - 2 * self.margen, tamano):
            self._espacio(tamano + 4)
            self._y -= tamano
            self._texto_alineado(self.margen, self.ancho - 2 * self.margen, self._y, linea, alineacion, tamano)
            self._y -= 4
        self._y -= 4

    def encabezado(self, texto: str, tamano: float = 8.5) -> None:
        """Rótulo en negritas alineado a la izquierda (p. ej. «DECLARACIONES» o «PRIMERA. OBJETO»)."""
        self._espacio(tamano + 30)
        self._y -= tamano + 2
        self._texto(self.margen, self._y, texto, tamano, True)
        self._y -= 6

    def tabla(self, columnas: list[Columna], filas: list[list[str]], total: list[str] | None = None,
              vacio: str = "Sin registros.", ancho: float | None = None) -> None:
        """Tabla con todas las celdas enmarcadas; la cabecera se repite en cada página.
        En `total` solo se enmarcan las celdas con texto (como la suma de superficie del listado oficial)."""
        util = ancho or (self.ancho - 2 * self.margen)
        x0 = (self.ancho - util) / 2
        suma = sum(c.ancho for c in columnas)
        anchos = [util * c.ancho / suma for c in columnas]

        def celdas(textos: list[str], negrita: bool, tamano: float, centrar: bool, solo_llenas: bool = False,
                   nueva_pagina: bool = True) -> None:
            envueltas = [_envolver(t, w - 6, tamano, negrita) for t, w in zip(textos, anchos)]
            alto = 8 + INTERLINEA * max(len(x) for x in envueltas)
            if nueva_pagina and self._y - alto < ABAJO:
                self._nueva_pagina()
                cabecera()
            x = x0
            for c, w, texto, lineas in zip(columnas, anchos, textos, envueltas):
                if texto or not solo_llenas:
                    self._caja(x, self._y - alto, w, alto)
                primera = self._y - (alto - INTERLINEA * len(lineas)) / 2 - tamano + 1
                for k, linea in enumerate(lineas):
                    self._texto_alineado(x + 3, w - 6, primera - INTERLINEA * k, linea,
                                         "centro" if centrar else c.alineacion, tamano, negrita)
                x += w
            self._y -= alto

        def cabecera() -> None:
            celdas([c.titulo.upper() for c in columnas], True, TAM_CABECERA, True, nueva_pagina=False)

        self._espacio(60)
        cabecera()
        if not filas:
            filas = [[vacio] + [""] * (len(columnas) - 1)]
        for fila in filas:
            celdas([t.upper() for t in fila], False, TAM_DATO, False)
        if total:
            celdas([t.upper() for t in total], True, TAM_DATO, False, solo_llenas=True)
        self._y -= 16

    def firmas(self, nombres: list[tuple[str, str]]) -> None:
        """Líneas de firma: (nombre, cargo)."""
        self._espacio(90)
        self._y -= 46
        ancho = (self.ancho - 2 * self.margen) / len(nombres)
        for n, (nombre, cargo) in enumerate(nombres):
            x = self.margen + n * ancho
            sangria = min(50, ancho * 0.1)
            self._ops().append(f"0 0 0 RG 0.6 w {x + sangria:.2f} {self._y:.2f} m "
                               f"{x + ancho - sangria:.2f} {self._y:.2f} l S")
            self._texto_alineado(x, ancho, self._y - 11, nombre.upper(), "centro", 8, True)
            self._texto_alineado(x, ancho, self._y - 21, cargo.upper(), "centro", 7)
            if nombre and not nombre.startswith("Por "):
                ancho_firma, alto = muestras.medidas(nombre, ancho - 2 * sangria, 34)
                self._ops().append(f"q {ancho_firma:.2f} 0 0 {alto:.2f} {x + (ancho - ancho_firma) / 2:.2f} "
                                   f"{self._y + 2:.2f} cm /Im{len(self._firmantes)} Do Q")
                self._firmantes.append(nombre)
                self._texto_alineado(x, ancho, self._y - 30, muestras.ROTULO, "centro", 6)
        self._y -= 40

    # ---- salida ----
    def construir(self) -> bytes:
        total = len(self._paginas)
        for n, ops in enumerate(self._paginas, start=1):
            if self.pie:
                ops.append(f"BT /F1 6.5 Tf {self.margen} 24 Td {_literal(self.pie)} Tj ET")
            etiqueta = str(n)
            x = self.ancho - self.margen - ancho_texto(etiqueta, 8)
            ops.append(f"BT /F1 8 Tf {x:.2f} 24 Td {_literal(etiqueta)} Tj ET")

        objetos: list[bytes] = [
            b"<< /Type /Catalog /Pages 2 0 R >>",
            b"",  # páginas, se llena abajo
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
        ]
        imagenes = ""
        for n, nombre in enumerate(self._firmantes):
            imagenes += f"/Im{n} {len(objetos) + 1} 0 R "
            objetos.append(muestras.objeto_pdf(nombre))
        hijos = []
        for ops in self._paginas:
            cuerpo = "\n".join(ops).encode("latin-1")
            numero = len(objetos) + 1
            hijos.append(f"{numero} 0 R")
            objetos.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.ancho:.0f} {self.alto:.0f}] "
                           f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> /XObject << {imagenes}>> >> "
                           f"/Contents {numero + 1} 0 R >>"
                           .encode("ascii"))
            objetos.append(f"<< /Length {len(cuerpo)} >>\nstream\n".encode("ascii") + cuerpo + b"\nendstream")
        objetos[1] = f"<< /Type /Pages /Count {total} /Kids [{' '.join(hijos)}] >>".encode("ascii")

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
        pdf.extend(f"trailer\n<< /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{inicio_xref}\n%%EOF\n"
                   .encode("ascii"))
        return bytes(pdf)
