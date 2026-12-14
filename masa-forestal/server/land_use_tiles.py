"""Teselas del mapa anual de cobertura y uso de suelo de MapBiomas México, recortado a un municipio.

La plataforma pública de MapBiomas (sin cuenta) devuelve, para un territorio y un año, una plantilla
XYZ de Google Earth Engine con la paleta oficial. El servidor solo obtiene y valida esa plantilla;
las imágenes las carga el navegador directamente desde earthengine.googleapis.com.
"""
import json
from pathlib import Path
import re
import socket
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, build_opener

from server.cartography import FOREST, LEAVES, YEARS
from server.mapbiomas_keys import MapBiomasKeys

API = 'https://prd.plataforma.mapbiomas.org/api/v1/mexico/maps/map'
TEMPLATE = re.compile(r'^https://earthengine\.googleapis\.com/v1/projects/mapbiomas/maps/[A-Za-z0-9_-]+/tiles/\{z\}/\{x\}/\{y\}$')
TTL_SECONDS = 3 * 3600
STATE_ID, STATE_TERRITORY = '15', '37-2-15'  # Estado de México completo


def log(message):
    """Línea breve en la terminal del servidor para diagnosticar consultas lentas o fallidas a MapBiomas."""
    if LOG: print(f'[MapBiomas {time.strftime("%H:%M:%S")}] {message}', flush=True)


LOG = True


class TileError(Exception):
    def __init__(self, status, code, message):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message


def territory_index(manifest_path):
    manifest = json.loads(Path(manifest_path).read_text(encoding='utf-8'))
    return {row['cvegeo']: row['territory_id'] for row in manifest['municipios']
            if row.get('estado') == 'completo' and re.fullmatch(r'\d+-\d+-\d+', str(row.get('territory_id', '')))}


LAYERS = {'cobertura': LEAVES, 'bosque': FOREST}  # bosque: solo las clases forestales (mapa de cambios de masa forestal)
# Categorías de uso de suelo (mapa «uso de suelo»): cada una se pide por separado y la página la colorea.
CATEGORIES = {'forestal': {88, 89, 3, 5, 9}, 'natural': {66, 45, 11}, 'agricola': {19, 36, 21}, 'ganadero': {15},
              'urbano': {24}, 'agua': {33, 34}, 'otros': {25, 27}}
LAYERS.update({f'cat-{key}': codes for key, codes in CATEGORIES.items()})
CLASS_LAYER = re.compile(r'^clases-(\d{1,3}(?:\.\d{1,3}){0,16})$')


def layer_codes(layer):
    """Clases de una capa: nombre fijo (cobertura, bosque, cat-…) o grupo libre «clases-19.21.36» (mapa de origen de los cambios)."""
    if layer in LAYERS:
        return LAYERS[layer]
    match = CLASS_LAYER.fullmatch(str(layer))
    if match:
        codes = [int(c) for c in match.group(1).split('.')]
        if codes == sorted(set(codes)) and set(codes) <= LEAVES:
            return set(codes)
    return None


def build_query(territory_id, year, layer='cobertura', keys=None):
    keys = keys or MapBiomasKeys.static().get()
    params = [('tenantId', 'mapbiomas'), ('subthemeKey', keys['coverage']), ('legendKey', keys['legend']), ('year', str(year))]
    params += [('pixelValue', str(code)) for code in sorted(layer_codes(layer))]
    params += [('propertyCode', ''), ('view3D', 'false'), ('territoryId', territory_id)]
    return API + '?' + urlencode(params)


class LandUseTiles:
    def __init__(self, manifest_path, fetch=None, clock=time.time, keys=None, sleep=time.sleep):
        self.index = territory_index(manifest_path)
        self.index[STATE_ID] = STATE_TERRITORY
        self.fetch = fetch or self._fetch
        self.clock = clock
        # Con una función de prueba se usan nombres fijos; en uso real se descubren en MapBiomas.
        self.keys = keys or (MapBiomasKeys() if fetch is None else MapBiomasKeys.static())
        self.cache = {}
        self.lock = threading.Lock()
        self.sleep = sleep
        # Como mucho 4 consultas simultáneas a MapBiomas: una comparación pide hasta 16 mapas a la vez
        # y, sin límite, MapBiomas tarda más o rechaza algunas (un año quedaba sin mapa).
        self.slots = threading.BoundedSemaphore(4)
        self.pending = {}

    @staticmethod
    def _fetch(url):
        opener = build_opener()
        request = Request(url, headers={'Accept': 'application/json', 'User-Agent': 'MasaForestalLocal/1.0'})
        with opener.open(request, timeout=45) as response:  # el mapa de todo el estado puede tardar
            if response.status != 200:
                raise TileError(502, 'mapbiomas_respuesta', 'MapBiomas no devolvió el mapa solicitado.')
            return json.loads(response.read(65536).decode('utf-8'))

    def request(self, municipality, year, layer):
        """Consulta a MapBiomas con reintentos: nombres renovados (400/404), saturación (429/5xx) y demoras."""
        refreshed = False
        for attempt in range(3):
            started = time.monotonic()
            try:
                with self.slots:
                    data = self.fetch(build_query(self.index[municipality], year, layer, self.keys.get(refresh=refreshed)))
                log(f'mapa {municipality} {year} {layer}: {time.monotonic() - started:.1f} s')
                return data
            except TileError:
                raise
            except HTTPError as exc:
                log(f'mapa {municipality} {year} {layer}: HTTP {exc.code} tras {time.monotonic() - started:.1f} s (intento {attempt + 1})')
                if exc.code in (400, 404) and not refreshed:  # MapBiomas renombró sus temas o leyendas
                    refreshed = True; continue
                if exc.code in (429, 500, 502, 503, 504) and attempt < 2:  # saturado: se espera y se reintenta
                    self.sleep(1.5 * (attempt + 1)); continue
                raise TileError(502, 'mapbiomas_rechazo', f'MapBiomas rechazó la consulta del mapa {year} (HTTP {exc.code}).') from None
            except (TimeoutError, socket.timeout):
                log(f'mapa {municipality} {year} {layer}: sin respuesta tras {time.monotonic() - started:.1f} s (intento {attempt + 1})')
                if attempt < 2: self.sleep(1.0); continue
                raise TileError(504, 'mapbiomas_demora', f'MapBiomas tardó demasiado en preparar el mapa {year}. Vuelve a intentarlo.') from None
            except (URLError, OSError, ValueError) as exc:
                log(f'mapa {municipality} {year} {layer}: sin conexión ({exc})')
                raise TileError(502, 'mapbiomas_sin_conexion', 'No se pudo consultar el mapa de MapBiomas. Revisa la conexión a internet.') from None
        raise TileError(502, 'mapbiomas_rechazo', f'MapBiomas no entregó el mapa {year}.')

    def template(self, municipality, year, layer='cobertura', refresh=False):
        if municipality not in self.index:
            raise TileError(422, 'municipio_invalido', 'Selecciona uno de los 125 municipios o todo el estado.')
        if not str(year).isdigit() or int(year) not in YEARS:
            raise TileError(422, 'anio_invalido', f'El mapa de uso de suelo está disponible para {min(YEARS)}–{max(YEARS)}.')
        if layer_codes(layer) is None:
            raise TileError(422, 'capa_invalida', 'Capa no reconocida: usa cobertura, bosque, cat-… o clases-… con clases MapBiomas en orden.')
        key = (municipality, int(year), layer)
        with self.lock:
            cached = self.cache.get(key)
            if cached and not refresh and self.clock() - cached['fetchedAt'] < TTL_SECONDS:
                return cached
            if refresh: self.cache.pop(key, None)  # la dirección caducó en Earth Engine
        # Si otra consulta ya está pidiendo este mismo mapa, se espera su resultado en vez de repetirla.
        with self.lock:
            event = self.pending.get(key)
            owner = event is None
            if owner: self.pending[key] = threading.Event()
        if not owner:
            event.wait(120)
            with self.lock:
                cached = self.cache.get(key)
            if cached: return cached
        try:
            try:
                data = self.request(municipality, int(year), layer)
            except TileError as exc:
                # Internet inestable (2026-12-13): con la caché vencida se entrega el último mapa guardado en vez de fallar.
                if exc.code in ('mapbiomas_sin_conexion', 'mapbiomas_demora'):
                    with self.lock:
                        viejo = self.cache.get(key)
                    if viejo: return {**viejo, 'stale': True}
                raise
            url = data.get('url') if isinstance(data, dict) else None
            if not isinstance(url, str) or not TEMPLATE.fullmatch(url):
                raise TileError(502, 'mapbiomas_respuesta', 'MapBiomas devolvió una dirección de mapa no reconocida.')
            result = {'municipality': municipality, 'year': int(year), 'layer': layer, 'tiles': url, 'fetchedAt': self.clock(),
                      'source': 'MapBiomas México · Colección 1 · mapa anual de cobertura y uso de suelo (30 m)',
                      'attribution': 'MapBiomas México (CC-BY-SA) · Google Earth Engine'}
            with self.lock:
                self.cache[key] = result
            return result
        finally:
            if owner:  # avisa a las consultas que esperaban este mismo mapa (ya está en caché si salió bien)
                with self.lock:
                    self.pending.pop(key).set()
