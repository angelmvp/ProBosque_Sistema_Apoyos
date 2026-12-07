"""Ubicación de los incendios forestales oficiales de CONAFOR (2017–2024) para un municipio o el estado.

Se consulta el servicio WFS público de IDEFOR (capas anuales «Concentrado Nacional de Polígonos de
Incendios Forestales»), en coordenadas geográficas (EPSG:4326). De cada polígono se entrega su punto
central, superficie, causa, vegetación y fecha. Solo se incluyen incendios en vegetación forestal
(bosque, selva o manglar), con la misma regla que scripts/importar_incendios_conafor.py.
Las respuestas se guardan en data/servidor/incendios/ para reutilizarlas sin conexión.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import importar_incendios_conafor as conafor  # noqa: E402

STATE_ID = '15'
BBOX = (-100.8, 18.2, -98.4, 20.4)  # margen alrededor del Estado de México
SOURCE = 'CONAFOR · Concentrado Nacional de Polígonos de Incendios Forestales (IDEFOR)'


class FireError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def fire_query(year, municipality):
    """2018+: filtro por clave de municipio. 2017 no la trae: se pide el estado y se filtra por nombre."""
    clause = "ClaveEdo = '15'" if year == 2017 else f"CLAVEINC LIKE '{year % 100:02d}-15-%'"
    if year != 2017 and municipality != STATE_ID:
        clause += f' AND CLAVEMUN = {int(municipality[2:])}'
    return conafor.WFS + '?' + urlencode({'service': 'WFS', 'version': '2.0.0', 'request': 'GetFeature',
        'typeNames': f'geonode:{conafor.LAYERS[year]}', 'outputFormat': 'application/json', 'srsName': 'EPSG:4326',
        'propertyName': ','.join(conafor.FIELDS[year] + ['the_geom']), 'CQL_FILTER': clause})


def centroid(geometry):
    """Centroide ponderado por área (fórmula del polígono) de un Polygon o MultiPolygon en lon/lat."""
    if not isinstance(geometry, dict):
        return None
    polygons = geometry.get('coordinates') if geometry.get('type') == 'MultiPolygon' else [geometry.get('coordinates')] if geometry.get('type') == 'Polygon' else []
    total = cx = cy = 0.0
    points = []
    for polygon in polygons or []:
        for k, ring in enumerate(polygon or []):
            sign = 1 if k == 0 else -1  # los huecos restan
            for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
                cross = x1 * y2 - x2 * y1
                total += sign * cross; cx += sign * (x1 + x2) * cross; cy += sign * (y1 + y2) * cross
            points += ring
    if abs(total) > 1e-14:
        return cx / (3 * total), cy / (3 * total)
    if points:
        return sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points)
    return None


def fires_from_features(features, year, municipality, index):
    out, skipped = [], 0
    for feature in features:
        r = conafor.normalize(feature.get('properties') or {}, year, index)
        if not r['cvegeo'] or (municipality != STATE_ID and r['cvegeo'] != municipality):
            continue
        if not conafor.FOREST.search(conafor.plain(r['vegetacion'])) or not (r['area_ha'] or 0) > 0:
            continue
        point = centroid(feature.get('geometry'))
        if not point or not (BBOX[0] <= point[0] <= BBOX[2] and BBOX[1] <= point[1] <= BBOX[3]):
            skipped += 1
            continue
        out.append({'year': year, 'lon': round(point[0], 5), 'lat': round(point[1], 5), 'areaHa': round(r['area_ha'], 3),
                    'cause': r['causa'], 'vegetation': r['vegetacion'], 'date': r['fecha'], 'id': r['clave'], 'municipality': r['cvegeo']})
    return out, skipped


class FireLocations:
    def __init__(self, root=ROOT, fetch=None):
        root = Path(root)
        self.index = conafor.municipality_index(root / 'data/municipios/catalogo.json')
        self.cache_dir = root / 'data/servidor/incendios'
        self.fetch = fetch or self._fetch
        self.lock = threading.Lock()

    @staticmethod
    def _fetch(url):
        request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'MasaForestalLocal/1.0'})
        with build_opener().open(request, timeout=120) as response:
            return json.loads(response.read().decode('utf-8'))

    def _year(self, municipality, year):
        path = self.cache_dir / f'{municipality}-{year}.json'
        with self.lock:
            if path.is_file():
                try:
                    return json.loads(path.read_text(encoding='utf-8'))
                except (OSError, ValueError):
                    pass
        try:
            data = self.fetch(fire_query(year, municipality))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            raise FireError(502, 'conafor_sin_conexion', 'No se pudo consultar la ubicación de los incendios en CONAFOR (IDEFOR). Revisa la conexión a internet.') from None
        if not isinstance(data, dict) or not isinstance(data.get('features'), list):
            raise FireError(502, 'conafor_respuesta', 'CONAFOR devolvió una respuesta no reconocida.')
        fires, skipped = fires_from_features(data['features'], year, municipality, self.index)
        result = {'year': year, 'fires': fires, 'skipped': skipped, 'layer': conafor.LAYERS[year],
                  'fetchedAt': datetime.now(timezone.utc).isoformat(timespec='seconds')}
        with self.lock:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(result, ensure_ascii=False), encoding='utf-8')
        return result

    def fires(self, municipality, start, end):
        if municipality != STATE_ID and municipality not in self.index:
            raise FireError(422, 'municipio_invalido', 'Selecciona uno de los 125 municipios o todo el estado.')
        if not (str(start).isdigit() and str(end).isdigit()) or int(start) >= int(end):
            raise FireError(422, 'rango_invalido', 'El año inicial debe ser anterior al final.')
        start, end = int(start), int(end)
        years = [y for y in sorted(conafor.LAYERS) if start < y <= end]  # el cambio ocurre después del año inicial
        fires, skipped = [], 0
        with ThreadPoolExecutor(max_workers=4) as pool:  # los años se piden en paralelo
            parts = list(pool.map(lambda y: self._year(municipality, y), years))
        for part in parts:
            fires += part['fires']; skipped += part['skipped']
        missing = [y for y in range(start + 1, end + 1) if y not in conafor.LAYERS]
        return {'municipality': municipality, 'from': start, 'to': end, 'years': years, 'missingYears': missing,
                'fires': fires, 'skipped': skipped, 'source': SOURCE}
