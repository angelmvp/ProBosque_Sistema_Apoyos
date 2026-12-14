"""Mapa de especies (tipos de bosque por especie dominante) de un municipio o del Estado de México.

Fuente: CONAFOR · IDEFOR, capa «Continuo Uso de Suelo y Vegetación Estado de México»
(geonode:mexico_usyv_geo), Vectorial de Recursos Forestales 1:50 000: imágenes RapidEye 2011–2012
con datos de campo del Inventario Estatal Forestal y de Suelos 2013–2014.

Los polígonos son muy detallados (decenas de MB por municipio), así que el mapa se dibuja con el
servicio WMS de CONAFOR y una paleta propia (SLD). El servidor calcula el porcentaje de cada tipo
dentro del límite INEGI contando los píxeles de una imagen sin suavizado, y lo guarda en
data/servidor/vegetacion/ para reutilizarlo sin conexión.
"""
from datetime import datetime, timezone
import json
import sys
import math
import os
from pathlib import Path
import struct
import threading
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener
from xml.sax.saxutils import escape
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.tile_cache import DiskCache  # noqa: E402
WMS = 'https://idefor.cnf.gob.mx/geoserver/wms'
LAYER = 'geonode:mexico_usyv_geo'
STATE_ID = '15'
SOURCE = ('CONAFOR · Continuo de Uso de Suelo y Vegetación del Estado de México, Vectorial de Recursos Forestales 1:50 000 '
          '(RapidEye 2011–2012 e Inventario Estatal Forestal y de Suelos 2013–2014)')
# Tipos de bosque por especie dominante, en el orden de la leyenda. values: TIP_VEG exactos de la capa.
CLASSES = [
    ('oyamel', 'Bosque de oyamel', 'Abies religiosa', '#008a17', ['Bosque de oyamel']),
    ('pino', 'Bosque de pino', 'Pinus', '#00b894', ['Bosque de pino']),
    ('pino_encino', 'Bosque mixto de pino y encino', 'Pinus y Quercus', '#257de0', ['Bosque de pino encino', 'Bosque de encino pino']),
    ('encino', 'Bosque de encino', 'Quercus', '#f2a600', ['Bosque de encino']),
    ('tascate', 'Bosque de táscate y cedro', 'Juniperus y Cupressus', '#6a4ce2', ['Bosque de táscate', 'Bosque de cedro']),
    ('mesofilo', 'Bosque mesófilo de montaña', 'Alnus, Clethra, Quercus y otras', '#ee7fac', ['Bosque mesófilo de montaña']),
    ('selva_baja', 'Selva baja caducifolia', 'Bursera, Lysiloma y otras', '#f47230', ['Selva baja caducifolia']),
    ('cultivado', 'Bosque cultivado (plantaciones)', 'Pinus, Eucalyptus, Cupressus', '#7a5c3a', ['Bosque cultivado']),
    ('otra_vegetacion', 'Otra vegetación natural', 'matorral, pastizal natural, pradera de alta montaña, tular', '#d6ccae',
     ['Matorral crasicaule', 'Matorral desértico rosétofilo', 'Pastizal halófilo', 'Pradera de alta montaña', 'Tular', 'Palmar natural', 'Vegetación halófila hidrófila']),
    ('no_forestal', 'No forestal', 'agricultura, pastizal inducido, zona urbana, agua, sin vegetación', '#e2e5e9',
     ['Agricultura de temporal', 'Agricultura de riego', 'Pastizal inducido', 'Pastizal cultivado', 'Zona urbana', 'Cuerpo de agua', 'Sin vegetación aparente', 'Asentamientos humanos']),
]
KEYS = [c[0] for c in CLASSES]


class VegetationError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def sld(keys=None):
    """Estilo SLD con la paleta propia; keys limita las clases dibujadas."""
    rules = []
    for key, name, _, color, values in CLASSES:
        if keys is not None and key not in keys: continue
        cond = ''.join(f'<ogc:PropertyIsEqualTo><ogc:PropertyName>TIP_VEG</ogc:PropertyName><ogc:Literal>{escape(v)}</ogc:Literal></ogc:PropertyIsEqualTo>' for v in values)
        if len(values) > 1: cond = f'<ogc:Or>{cond}</ogc:Or>'
        rules.append(f'<Rule><Name>{key}</Name><ogc:Filter>{cond}</ogc:Filter><PolygonSymbolizer><Fill><CssParameter name="fill">{color}</CssParameter></Fill></PolygonSymbolizer></Rule>')
    return ('<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld" xmlns:ogc="http://www.opengis.net/ogc">'
            f'<NamedLayer><Name>{LAYER}</Name><UserStyle><FeatureTypeStyle>{"".join(rules)}</FeatureTypeStyle></UserStyle></NamedLayer></StyledLayerDescriptor>')


def getmap(bbox, width, height, keys=None, raw=False):
    params = {'service': 'WMS', 'version': '1.1.1', 'request': 'GetMap', 'layers': LAYER, 'styles': '', 'srs': 'EPSG:4326',
              'bbox': ','.join(f'{v:.6f}' for v in bbox), 'width': width, 'height': height, 'format': 'image/png', 'transparent': 'true',
              'SLD_BODY': sld(keys)}
    if raw: params['format_options'] = 'antialiasing:none'
    return WMS + '?' + urlencode(params)


def decode_png(data):
    """PNG → (ancho, alto, filas de tuplas RGBA). Admite color RGB, RGBA y paleta de 8 bits."""
    if data[:8] != b'\x89PNG\r\n\x1a\n': raise ValueError('No es PNG')
    pos, idat, palette, trns = 8, b'', None, b''
    while pos < len(data):
        length, kind = struct.unpack('>I4s', data[pos:pos + 8]); body = data[pos + 8:pos + 8 + length]; pos += 12 + length
        if kind == b'IHDR': width, height, depth, ctype, _, _, interlace = struct.unpack('>IIBBBBB', body)
        elif kind == b'PLTE': palette = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif kind == b'tRNS': trns = body
        elif kind == b'IDAT': idat += body
        elif kind == b'IEND': break
    if depth != 8 or interlace or ctype not in (2, 3, 6): raise ValueError('Formato PNG no admitido')
    bpp = {2: 3, 3: 1, 6: 4}[ctype]; stride = width * bpp; raw = zlib.decompress(idat)
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(height):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0; b = prev[x]; c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        prev = line
        if ctype == 3:
            rows.append([palette[v] + ((trns[v],) if v < len(trns) else (255,)) for v in line])
        elif ctype == 2:
            rows.append([tuple(line[k:k + 3]) + (255,) for k in range(0, stride, 3)])
        else:
            rows.append([tuple(line[k:k + 4]) for k in range(0, stride, 4)])
    return width, height, rows


def simplify(ring, tol):
    """Douglas-Peucker iterativo; reduce los vértices del límite para contar píxeles más rápido."""
    if len(ring) < 5: return ring
    keep = [False] * len(ring); keep[0] = keep[-1] = True; stack = [(0, len(ring) - 1)]
    while stack:
        a, b = stack.pop(); (x1, y1), (x2, y2) = ring[a], ring[b]; dx, dy = x2 - x1, y2 - y1; norm = math.hypot(dx, dy)
        best, index = 0.0, None
        for i in range(a + 1, b):
            x, y = ring[i]
            d = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm if norm else math.hypot(x - x1, y - y1)
            if d > best: best, index = d, i
        if index is not None and best > tol: keep[index] = True; stack += [(a, index), (index, b)]
    return [p for p, k in zip(ring, keep) if k]


def prepare(polygons, tol=0.0004):
    """Aristas del (multi)polígono simplificado y su rango de latitudes."""
    edges = []
    for polygon in polygons:
        for ring in polygon:
            r = simplify(list(ring), tol)
            edges += [(x1, y1, x2, y2) for (x1, y1), (x2, y2) in zip(r, r[1:] + r[:1]) if y1 != y2]
    ys = [e[1] for e in edges] + [e[3] for e in edges]
    return {'edges': edges, 'ymin': min(ys) if ys else 0, 'ymax': max(ys) if ys else 0}


def scanline_spans(territory, y):
    """Intervalos x dentro del territorio en la latitud y (regla par-impar)."""
    if not territory['ymin'] <= y <= territory['ymax']: return []
    xs = sorted(x1 + (y - y1) * (x2 - x1) / (y2 - y1) for x1, y1, x2, y2 in territory['edges'] if (y1 > y) != (y2 > y))
    return list(zip(xs[0::2], xs[1::2]))


def class_shares(rows, bbox, width, height, territories):
    """Píxeles por clase dentro de los territorios (lista de multipolígonos)."""
    colors = {tuple(int(c[3][i:i + 2], 16) for i in (1, 3, 5)): c[0] for c in CLASSES}
    counts = {k: 0 for k in KEYS}; inside_total = 0
    west, south, east, north = bbox
    for j in range(height):
        lat = north - (j + .5) * (north - south) / height
        row = rows[j]
        for territory in territories:
            for x0, x1 in scanline_spans(territory, lat):
                i0 = max(0, int((x0 - west) / (east - west) * width + .5)); i1 = min(width, int((x1 - west) / (east - west) * width + .5))
                for i in range(i0, i1):
                    inside_total += 1
                    r, g, b, a = row[i]
                    if a < 128: continue
                    key = colors.get((r, g, b))
                    if key is None:  # color cercano (por si el servidor reduce la paleta)
                        key = min(colors.items(), key=lambda kv: sum((u - v) ** 2 for u, v in zip(kv[0], (r, g, b))))[1]
                    counts[key] += 1
    return counts, inside_total


def tile_bbox(z, x, y):
    n = 2 ** z
    lat = lambda t: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * t / n))))
    return (x / n * 360 - 180, lat(y + 1), (x + 1) / n * 360 - 180, lat(y))


def tiles_for_bounds(bbox, across=4, min_zoom=9, max_zoom=13, max_tiles=64):
    """Misma rejilla que tilesForBounds() de la página."""
    west, south, east, north = bbox
    lon_x = lambda lon, n: math.floor((lon + 180) / 360 * n)
    lat_y = lambda lat, n: math.floor((1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n)
    z = max(min_zoom, min(max_zoom, round(math.log2(360 * across / max(east - west, 1e-6)))))
    while z >= min_zoom:
        n = 2 ** z; x0, x1, y0, y1 = lon_x(west, n), lon_x(east, n), lat_y(north, n), lat_y(south, n)
        if (x1 - x0 + 1) * (y1 - y0 + 1) <= max_tiles or z == min_zoom:
            return [(z, x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)]
        z -= 1
    return []


class VegetationMap:
    def __init__(self, root=ROOT, fetch=None):
        root = Path(root)
        self.geometry_path = root / 'data/municipios/municipios-wgs84.geojson'
        self.cache_dir = root / 'data/servidor/vegetacion'
        # Teselas de especies con tope de tamaño (40 % del límite general MAF_CACHE_MB).
        self.tile_cache = DiskCache(self.cache_dir / 'teselas', int(float(os.environ.get('MAF_CACHE_MB', '300')) * .4 * 1024 * 1024))
        self.fetch = fetch or self._fetch
        self.lock = threading.Lock()
        self._municipalities = None

    @staticmethod
    def _fetch(url):
        with build_opener().open(Request(url, headers={'User-Agent': 'MasaForestalLocal/1.0'}), timeout=170) as response:
            return response.read()

    def municipalities(self):
        if self._municipalities is None:
            data = json.loads(self.geometry_path.read_text(encoding='utf-8'))
            out = {}
            for f in data['features']:
                g = f['geometry']; polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
                out[f['properties']['cvegeo']] = [[[tuple(p[:2]) for p in ring] for ring in poly] for poly in polys]
            self._municipalities = out
        return self._municipalities

    def tile(self, z, x, y, keys):
        """Tesela 256 × 256 (rejilla XYZ) dibujada por el WMS de CONAFOR con la paleta propia; se guarda en disco."""
        try:
            z, x, y = int(z), int(x), int(y)
        except (TypeError, ValueError):
            raise VegetationError(422, 'tesela_invalida', 'Tesela inválida.') from None
        chosen = [k for k in KEYS if k in set(str(keys).split(','))] if keys else list(KEYS)
        n = 2 ** z
        if not (5 <= z <= 15 and 0 <= x < n and 0 <= y < n) or not chosen:
            raise VegetationError(422, 'tesela_invalida', 'Tesela inválida.')
        lat = lambda t: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * t / n))))
        west, east, north, south = x / n * 360 - 180, (x + 1) / n * 360 - 180, lat(y), lat(y + 1)
        if not (-101.0 <= east and west <= -98.3 and 18.1 <= north and south <= 20.5):
            raise VegetationError(422, 'tesela_invalida', 'La tesela está fuera del Estado de México.')
        path = self.tile_cache.path(''.join(str(KEYS.index(k)) for k in chosen), z, x, f'{y}.png')
        cached = self.tile_cache.read(path)
        if cached:
            return cached
        try:
            data = self.fetch(getmap((west, south, east, north), 256, 256, chosen))
        except (HTTPError, URLError, TimeoutError, OSError):
            raise VegetationError(502, 'conafor_sin_conexion', 'No se pudo consultar el mapa de vegetación de CONAFOR (IDEFOR).') from None
        if data[:8] != b'\x89PNG\r\n\x1a\n':
            raise VegetationError(502, 'conafor_respuesta', 'CONAFOR devolvió una imagen no reconocida.')
        self.tile_cache.write(path, data)
        return data

    def summary(self, municipality):
        all_m = self.municipalities()
        if municipality != STATE_ID and municipality not in all_m:
            raise VegetationError(422, 'municipio_invalido', 'Selecciona uno de los 125 municipios o todo el estado.')
        path = self.cache_dir / f'{municipality}.json'
        with self.lock:
            if path.is_file():
                try:
                    return json.loads(path.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    pass
        polygons = list(all_m.values()) if municipality == STATE_ID else [all_m[municipality]]
        pts = [p for t in polygons for poly in t for ring in poly for p in ring]
        bbox = (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts))
        territories = [prepare(t) for t in polygons]
        # Se cuentan píxeles de las mismas teselas que muestra la página (quedan guardadas para el mapa).
        tiles = tiles_for_bounds(bbox)
        try:
            with ThreadPoolExecutor(max_workers=6) as pool:
                images = list(pool.map(lambda t: self.tile(t[0], t[1], t[2], ''), tiles))
        except VegetationError:
            raise
        counts, total = {k: 0 for k in KEYS}, 0
        try:
            for (z, x, y), image in zip(tiles, images):
                w, h, rows = decode_png(image)
                part, inside = class_shares(rows, tile_bbox(z, x, y), w, h, territories)
                total += inside
                for k in KEYS: counts[k] += part[k]
        except (ValueError, KeyError, struct.error, zlib.error):
            raise VegetationError(502, 'conafor_respuesta', 'CONAFOR devolvió una imagen no reconocida.') from None
        classified = sum(counts.values())
        classes = [{'key': key, 'name': name, 'species': species, 'color': color, 'values': values,
                    'pct': round(100 * counts[key] / total, 2) if total else 0}
                   for key, name, species, color, values in CLASSES]
        result = {'municipality': municipality, 'classes': classes, 'coveragePct': round(100 * classified / total, 1) if total else 0,
                  'layer': LAYER, 'wms': WMS, 'source': SOURCE, 'fetchedAt': datetime.now(timezone.utc).isoformat(timespec='seconds')}
        with self.lock:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
        return result
