"""Teselas compuestas: una sola imagen por zona, ya coloreada, para el uso de suelo y para los cambios de bosque.

Antes, cada zona del mapa de uso de suelo eran 7 imágenes (una por categoría) y la del mapa de cambios unas 15,
combinadas en el navegador con filtros y máscaras SVG: muchas peticiones (el navegador solo hace 6 a la vez al
servidor local) y mucho trabajo de dibujo. Ahora el servidor lee la tesela de cobertura de MapBiomas de cada año
(cada clase tiene un color exacto de su leyenda), decide la categoría o el tipo de cambio de cada píxel y entrega
una imagen de paleta pequeña, que además se guarda en disco.

Los colores y grupos son los mismos de web/prototipo/dist/domain.js (LAND_USE_CATEGORIES, ORIGIN_RULES y
CHANGE_ORIGIN_COLORS); tests/test_composite_tiles.py comprueba que coincidan.
"""
from array import array
import struct
import sys
import zlib

from server.tile_cache import PNG, DiskCache, MemoryLRU

FOREST = {88, 89, 3, 5}
# Colores exactos de cada clase en las teselas de cobertura de MapBiomas (leyenda de la colección).
CLASS_COLORS = {88: '#329c5a', 89: '#6bd46c', 3: '#1f8d49', 5: '#04381d', 66: '#a89358', 45: '#807a40', 11: '#519799',
                15: '#edde8e', 36: '#d082de', 19: '#c27ba0', 9: '#7a5900', 21: '#ffefc3', 24: '#d4271e', 25: '#db4d4f',
                33: '#2532e4', 34: '#93dfe6', 27: '#ffffff'}
CATEGORIES = [('forestal', '#008a17', [88, 89, 3, 5, 9]), ('natural', '#00b894', [66, 45, 11]), ('agricola', '#f2a600', [19, 36, 21]),
              ('ganadero', '#ee7fac', [15]), ('urbano', '#ec4647', [24]), ('agua', '#257de0', [33, 34]), ('otros', '#a3a8b0', [25, 27])]
STABLE_COLOR = '#cfe0cf'
LOSS = [('agricola', [19, 36, 21], '#f2a600'), ('pastizal', [15], '#ee7fac'), ('plantacion', [9], '#8c564b'), ('urbano', [24], '#d62728'),
        ('agua', [33, 34], '#6a4ce2'), ('sin_vegetacion', [25], '#f47230'), ('degradacion', [66, 45, 11], '#b5651d'), ('no_observado', [27], '#9ca3af')]
GAIN = [('recuperacion_agropecuaria', [19, 36, 21, 15], '#0b6e3c'), ('regeneracion', [66, 45, 11], '#00b894'), ('plantacion_a_bosque', [9], '#257de0'),
        ('revegetacion', [24, 25, 33, 34], '#1f3f8f'), ('no_observado', [27], '#cbd5e1')]
CHANGE_IDS = ['estable'] + [f'perdida:{k}' for k, _, _ in LOSS] + [f'ganancia:{k}' for k, _, _ in GAIN]


def rgb(hex_color):
    return tuple(int(hex_color[i:i + 2], 16) for i in (1, 3, 5))


def read_classes(data):
    """Código de clase MapBiomas por píxel (0 = sin dato) de una tesela de cobertura de 256 × 256."""
    if data[:3] == b'\xff\xd8\xff':
        # Earth Engine entrega en JPEG las teselas sin zonas transparentes (el centro del estado): ver jpeg_decode.py.
        from server.jpeg_decode import classify
        return classify(data, {code: rgb(color) for code, color in CLASS_COLORS.items()})
    pos, idat, ihdr = 8, [], None
    while pos < len(data):
        length, kind = struct.unpack('>I4s', data[pos:pos + 8]); body = data[pos + 8:pos + 8 + length]; pos += 12 + length
        if kind == b'IHDR': ihdr = struct.unpack('>IIBBBBB', body)
        elif kind == b'IDAT': idat.append(body)
        elif kind == b'IEND': break
    width, height, depth, ctype, _, _, interlace = ihdr
    raw = zlib.decompress(b''.join(idat))
    stride = width * 4 + 1
    codes = bytearray(width * height)
    lookup = {}
    for code, color in CLASS_COLORS.items():
        r, g, b = rgb(color); lookup[r | g << 8 | b << 16 | 255 << 24] = code
    if depth == 8 and ctype == 6 and not interlace and all(raw[y * stride] == 0 for y in range(height)):
        # Caso de Earth Engine: RGBA sin filtro por fila. Cada píxel se lee como un entero de 32 bits.
        for y in range(height):
            row = array('I'); row.frombytes(raw[y * stride + 1:(y + 1) * stride])
            if sys.byteorder == 'big': row.byteswap()
            base = y * width
            for x, value in enumerate(row):
                if value >> 24 > 128:
                    codes[base + x] = lookup.get(value) or nearest(value, lookup)
        return codes
    from server.vegetation_map import decode_png  # otros formatos: decodificador general
    _, _, rows = decode_png(data)
    for y, row in enumerate(rows):
        for x, (r, g, b, a) in enumerate(row):
            if a > 128:
                value = r | g << 8 | b << 16 | 255 << 24
                codes[y * width + x] = lookup.get(value) or nearest(value, lookup)
    return codes


def nearest(value, lookup):
    r, g, b = value & 255, value >> 8 & 255, value >> 16 & 255
    best = min(lookup, key=lambda k: ((k & 255) - r) ** 2 + ((k >> 8 & 255) - g) ** 2 + ((k >> 16 & 255) - b) ** 2)
    lookup[value] = lookup[best]  # se recuerda para el resto de la tesela
    return lookup[best]


def palette_png(indices, colors, width=256, height=256):
    """PNG de paleta (1 byte por píxel; índice 0 transparente): de 0.3 a 6 KB por tesela."""
    chunk = lambda kind, body: struct.pack('>I', len(body)) + kind + body + struct.pack('>I', zlib.crc32(kind + body) & 0xffffffff)
    plte = b''.join(bytes(rgb(c)) for c in ['#000000'] + colors)
    trns = b'\x00' + b'\xff' * len(colors)
    raw = b''.join(b'\x00' + bytes(indices[y * width:(y + 1) * width]) for y in range(height))
    return (PNG + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 3, 0, 0, 0)) + chunk(b'PLTE', plte)
            + chunk(b'tRNS', trns) + chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b''))


def land_use_indices(codes, hidden=frozenset()):
    table = bytearray(256)
    for i, (key, _, members) in enumerate(CATEGORIES, start=1):
        if key not in hidden:
            for code in members: table[code] = i
    return codes.translate(table)


def change_indices(before, after, hidden=frozenset(), grow=False):
    """Índice de paleta: 0 sin bosque o sin dato · 1 bosque sin cambio · 2… un índice por origen (orden de CHANGE_IDS)."""
    loss = {code: CHANGE_IDS.index(f'perdida:{k}') for k, codes, _ in LOSS for code in codes}
    gain = {code: CHANGE_IDS.index(f'ganancia:{k}') for k, codes, _ in GAIN for code in codes}
    hidden_idx = {CHANGE_IDS.index(h) for h in hidden if h in CHANGE_IDS}
    out = bytearray(len(before)); changed = []
    for p, (f, t) in enumerate(zip(before, after)):
        if not f or not t: continue
        ff, tf = f in FOREST, t in FOREST
        group = 0 if ff and tf else loss.get(t) if ff else gain.get(f) if tf else None  # posición en CHANGE_IDS
        if group is None or group in hidden_idx: continue
        out[p] = group + 1  # +1: el índice 0 de la paleta es transparente; 1 = bosque sin cambio
        if group: changed.append(p)
    if grow:  # zoom lejano: los parches de un píxel se dibujan de 3 × 3 para que se vean (como antes en el navegador)
        size = 256
        for p in changed:
            x, y, value = p % size, p // size, out[p]
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (y + dy) * size + x + dx
                    if 0 <= x + dx < size and 0 <= y + dy < size and out[q] <= 1: out[q] = value
    return out


class CompositeTiles:
    def __init__(self, map_tiles, cache=None):
        self.map_tiles = map_tiles  # MapTileCache: teselas de cobertura de MapBiomas guardadas en disco
        self.cache = cache or DiskCache(map_tiles.cache.dir / '_compuestas', map_tiles.cache.max_bytes // 2)
        # Clases ya decodificadas (64 KB por tesela, máx. 12 MB): el uso de suelo de un año y el mapa de cambios
        # usan la misma tesela de cobertura y no la vuelven a leer ni decodificar.
        self.decoded = MemoryLRU(12 * 1024 * 1024)

    def _classes(self, year, z, x, y):
        key = (int(year), int(z), int(x), int(y))
        codes = self.decoded.get(key)
        if codes is None:
            data, _ = self.map_tiles.get('cobertura', year, z, x, y)
            codes = read_classes(data); self.decoded.put(key, codes)
        return codes

    def land_use(self, year, z, x, y, hidden=frozenset()):
        hidden = frozenset(k for k in hidden if k in {c[0] for c in CATEGORIES})
        path = self.cache.path('uso', '-'.join(sorted(hidden)) or 'todo', int(year), int(z), int(x), f'{int(y)}.png')
        data = self.cache.read(path)
        if data: return data
        with self.cache.key_lock(path):  # una sola consulta arma y guarda cada imagen
            data = self.cache.read(path)
            if data: return data
            data = palette_png(land_use_indices(self._classes(year, z, x, y), hidden), [c[1] for c in CATEGORIES])
            self.cache.save(path, data)
            return data

    def change(self, start, end, z, x, y, hidden=frozenset()):
        hidden = frozenset(k for k in hidden if k in CHANGE_IDS)
        path = self.cache.path('cambios', f'{int(start)}-{int(end)}', '-'.join(sorted(hidden)).replace(':', '_') or 'todo', int(z), int(x), f'{int(y)}.png')
        data = self.cache.read(path)
        if data: return data
        with self.cache.key_lock(path):
            data = self.cache.read(path)
            if data: return data
            indices = change_indices(self._classes(start, z, x, y), self._classes(end, z, x, y), hidden, grow=int(z) <= 11)
            data = palette_png(indices, [STABLE_COLOR] + [c for _, _, c in LOSS] + [c for _, _, c in GAIN])
            self.cache.save(path, data)
            return data
