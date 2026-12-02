"""Teselas del mapa anual de cobertura y uso de suelo de MapBiomas México, recortado a un municipio.

La plataforma pública de MapBiomas (sin cuenta) devuelve, para un territorio y un año, una plantilla
XYZ de Google Earth Engine con la paleta oficial. El servidor solo obtiene y valida esa plantilla;
las imágenes las carga el navegador directamente desde earthengine.googleapis.com.
"""
import json
from pathlib import Path
import re
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from server.cartography import LEAVES, YEARS

API = 'https://prd.plataforma.mapbiomas.org/api/v1/mexico/maps/map'
TEMPLATE = re.compile(r'^https://earthengine\.googleapis\.com/v1/projects/mapbiomas/maps/[A-Za-z0-9_-]+/tiles/\{z\}/\{x\}/\{y\}$')
TTL_SECONDS = 3 * 3600
STATE_ID, STATE_TERRITORY = '15', '37-2-15'  # Estado de México completo


class TileError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def territory_index(manifest_path):
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    return {row['cvegeo']: row['territory_id'] for row in manifest['municipios']
            if row.get('estado') == 'completo' and re.fullmatch(r'\d+-\d+-\d+', str(row.get('territory_id', '')))}


def build_query(territory_id, year):
    params = [('tenantId', 'mapbiomas'), ('subthemeKey', 'coverage_lclu'), ('legendKey', 'default'), ('year', str(year))]
    params += [('pixelValue', str(code)) for code in sorted(LEAVES)]
    params += [('propertyCode', ''), ('view3D', 'false'), ('territoryId', territory_id)]
    return API + '?' + urlencode(params)


class LandUseTiles:
    def __init__(self, manifest_path, fetch=None, clock=time.time):
        self.index = territory_index(manifest_path)
        self.index[STATE_ID] = STATE_TERRITORY
        self.fetch = fetch or self._fetch
        self.clock = clock
        self.cache = {}
        self.lock = threading.Lock()

    @staticmethod
    def _fetch(url):
        opener = build_opener()
        request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'MasaForestalLocal/1.0'})
        with opener.open(request, timeout=20) as response:
            if response.status != 200:
                raise TileError(502, 'mapbiomas_respuesta', 'MapBiomas no devolvió el mapa solicitado.')
            return json.loads(response.read(65536).decode('utf-8'))

    def template(self, municipality, year):
        if municipality not in self.index:
            raise TileError(422, 'municipio_invalido', 'Selecciona uno de los 125 municipios o todo el estado.')
        if not str(year).isdigit() or int(year) not in YEARS:
            raise TileError(422, 'anio_invalido', f'El mapa de uso de suelo está disponible para {min(YEARS)}–{max(YEARS)}.')
        key = (municipality, int(year))
        with self.lock:
            cached = self.cache.get(key)
            if cached and self.clock() - cached['fetchedAt'] < TTL_SECONDS:
                return cached
        try:
            data = self.fetch(build_query(self.index[municipality], int(year)))
        except TileError:
            raise
        except (HTTPError, URLError, TimeoutError, OSError, ValueError):
            raise TileError(502, 'mapbiomas_sin_conexion', 'No se pudo consultar el mapa de MapBiomas. Revisa la conexión a internet.') from None
        url = data.get('url') if isinstance(data, dict) else None
        if not isinstance(url, str) or not TEMPLATE.fullmatch(url):
            raise TileError(502, 'mapbiomas_respuesta', 'MapBiomas devolvió una dirección de mapa no reconocida.')
        result = {'municipality': municipality, 'year': int(year), 'tiles': url, 'fetchedAt': self.clock(),
                  'source': 'MapBiomas México · Colección 1 · mapa anual de cobertura y uso de suelo (30 m)',
                  'attribution': 'MapBiomas México (CC-BY-SA) · Google Earth Engine'}
        with self.lock:
            self.cache[key] = result
        return result
