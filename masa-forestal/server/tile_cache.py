"""Caché en disco de las teselas de mapas (MapBiomas / Earth Engine y CONAFOR), con límite de tamaño.

Por qué: MapBiomas entrega una dirección de mapa nueva cada vez que se le pide (y el servidor la pedía
de nuevo tras reiniciarse o cada 3 h), así que el navegador no podía reutilizar las imágenes y las volvía
a descargar de Google. Ahora el servidor guarda cada tesela una sola vez con una clave estable
(capa, año, z, x, y) y la entrega con caché larga del navegador. Se usa el mapa de todo el Estado de México
para todas las consultas (la página recorta cada municipio), así que un municipio reutiliza las teselas del estado.

Peso: cada tesela pesa de 1 a 20 KB. Cuando la carpeta supera el límite (MAF_CACHE_MB, 300 MB por omisión)
se borran las teselas usadas hace más tiempo hasta quedar en el 80 %.
"""
from collections import OrderedDict
import math
import os
import queue
import sys
from pathlib import Path
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener

PNG = b'\x89PNG\r\n\x1a\n'
JPEG = b'\xff\xd8\xff'
STATE_BBOX = (-101.0, 18.1, -98.3, 20.5)  # margen alrededor del Estado de México


def tile_bbox(z, x, y):
    n = 2 ** z
    lat = lambda t: math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * t / n))))
    return x / n * 360 - 180, lat(y + 1), (x + 1) / n * 360 - 180, lat(y)


def valid_tile(z, x, y, zoom=(5, 15)):
    """z/x/y enteros, dentro de la rejilla y tocando el Estado de México."""
    try:
        z, x, y = int(z), int(x), int(y)
    except (TypeError, ValueError):
        return None
    n = 2 ** z
    if not (zoom[0] <= z <= zoom[1] and 0 <= x < n and 0 <= y < n):
        return None
    west, south, east, north = tile_bbox(z, x, y)
    if east < STATE_BBOX[0] or west > STATE_BBOX[2] or north < STATE_BBOX[1] or south > STATE_BBOX[3]:
        return None
    return z, x, y


class MemoryLRU:
    """Diccionario con tope en bytes: al pasarlo se descarta lo usado hace más tiempo."""

    def __init__(self, max_bytes, size=len):
        self.max_bytes, self.size = max_bytes, size
        self.items, self.bytes, self.lock = OrderedDict(), 0, threading.Lock()

    def get(self, key):
        with self.lock:
            value = self.items.get(key)
            if value is not None: self.items.move_to_end(key)
            return value

    def put(self, key, value):
        with self.lock:
            old = self.items.pop(key, None)
            if old is not None: self.bytes -= self.size(old)
            self.items[key] = value; self.bytes += self.size(value)
            while self.bytes > self.max_bytes and len(self.items) > 1:
                _, gone = self.items.popitem(last=False); self.bytes -= self.size(gone)


class BackgroundWriter:
    """Un hilo que escribe en disco las teselas nuevas, en orden, sin hacer esperar a las respuestas."""

    def __init__(self):
        self.jobs = queue.Queue(); self.thread = None; self.lock = threading.Lock()

    def put(self, job):
        with self.lock:
            if self.thread is None or not self.thread.is_alive():
                self.thread = threading.Thread(target=self.run, name='escritura-teselas', daemon=True); self.thread.start()
        self.jobs.put(job)

    def run(self):
        while True:
            cache, path, data = self.jobs.get()
            try:
                if not path.exists(): cache.write(path, data)
            finally:
                self.jobs.task_done()

    def flush(self):
        self.jobs.join()


WRITER = BackgroundWriter()


class DiskCache:
    """Archivos pequeños en una carpeta con tope de tamaño; se descartan los usados hace más tiempo."""

    def __init__(self, directory, max_bytes=None, memory_bytes=16 * 1024 * 1024):
        self.dir = Path(directory)
        self.max_bytes = max_bytes if max_bytes is not None else int(float(os.environ.get('MAF_CACHE_MB', '300')) * 1024 * 1024)
        self.lock = threading.Lock()
        self.size = None  # se calcula la primera vez que hace falta
        # Un candado por archivo (64 candados repartidos por nombre): dos consultas de la misma tesela no la
        # descargan ni la escriben a la vez. En Windows, reemplazar un archivo que otra consulta está leyendo
        # falla (PermissionError) y esa parte del mapa quedaba vacía.
        self.key_locks = [threading.Lock() for _ in range(64)]
        self.memory = MemoryLRU(memory_bytes)  # teselas recientes en memoria: sin leer el disco en cada petición

    def key_lock(self, path):
        return self.key_locks[hash(str(path)) % len(self.key_locks)]

    def path(self, *parts):
        return self.dir.joinpath(*map(str, parts))

    def read(self, path):
        hit = self.memory.get(str(path))
        if hit is not None:
            return hit
        try:
            data = path.read_bytes()
            # Marca de uso reciente para descartar primero lo que no se usa; solo si es de hace más de 6 h
            # (cambiar la fecha en cada lectura es una escritura más en disco y en Windows la revisa el antivirus).
            if time.time() - path.stat().st_mtime > 6 * 3600:
                os.utime(path)
        except OSError:
            return None
        self.memory.put(str(path), data)
        return data

    def save(self, path, data):
        """Deja la tesela en memoria al instante y la escribe en disco en segundo plano (la respuesta no espera al disco)."""
        self.memory.put(str(path), data)
        WRITER.put((self, path, data))

    def write(self, path, data):
        """Guarda sin romper la respuesta: si el disco o Windows lo impiden, la tesela se entrega igual (no queda guardada)."""
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_name(f'{path.name}.{threading.get_ident()}.tmp')
            tmp.write_bytes(data)
            old = path.stat().st_size if path.exists() else 0
            replaced = False
            for attempt in range(5):
                try:
                    os.replace(tmp, path); replaced = True
                    break
                except PermissionError:  # Windows: otra consulta tiene el archivo abierto en ese instante
                    time.sleep(.05 * (attempt + 1))
            if not replaced:
                try: tmp.unlink()
                except OSError: pass
                return
        except OSError as exc:
            print(f'[Caché] no se pudo guardar {path.name}: {exc}', file=sys.stderr, flush=True)
            return
        with self.lock:
            if self.size is None:
                self.size = self._scan()
            else:
                self.size += len(data) - old
            if self.size > self.max_bytes:
                self._prune()

    def _files(self):
        # Las subcarpetas que empiezan con «_» (p. ej. _compuestas) tienen su propio tope y no se cuentan aquí.
        if not self.dir.exists(): return []
        return [p for p in self.dir.rglob('*') if p.is_file() and not p.name.endswith('.tmp') and not any(part.startswith('_') for part in p.relative_to(self.dir).parts[:-1])]

    def _scan(self):
        return sum(p.stat().st_size for p in self._files())

    def _prune(self):
        files = sorted(self._files(), key=lambda p: p.stat().st_mtime)
        target = int(self.max_bytes * .8)
        for p in files:
            if self.size <= target:
                break
            try:
                size = p.stat().st_size
                p.unlink()
                self.size -= size
            except OSError:
                pass

    def stats(self):
        with self.lock:
            if self.size is None:
                self.size = self._scan()
            return {'bytes': self.size, 'maxBytes': self.max_bytes, 'files': len(self._files())}


class MapTileCache:
    """Teselas de MapBiomas por capa y año, guardadas en data/servidor/teselas/."""

    def __init__(self, root, tiles, fetch=None, cache=None, sleep=time.sleep):
        self.tiles = tiles  # LandUseTiles: entrega la plantilla vigente del mapa del estado
        self.cache = cache or DiskCache(Path(root) / 'data/servidor/teselas')
        self.fetch = fetch or self._fetch
        self.sleep = sleep
        self.slots = threading.BoundedSemaphore(8)

    @staticmethod
    def _fetch(url):
        request = Request(url, headers={'User-Agent': 'MasaForestalLocal/1.0'})
        with build_opener().open(request, timeout=30) as response:
            return response.read(2_000_000)

    def get(self, layer, year, z, x, y):
        from server.land_use_tiles import STATE_ID, TileError, layer_codes
        from server.cartography import YEARS
        tile = valid_tile(z, x, y, (5, 14))
        if layer_codes(layer) is None or not str(year).isdigit() or int(year) not in YEARS or tile is None:
            raise TileError(422, 'tesela_invalida', 'Tesela inválida.')
        z, x, y = tile; year = int(year)
        path = self.cache.path(layer, year, z, x, f'{y}.png')
        data = self.cache.read(path)
        if data:
            return data, True
        with self.cache.key_lock(path):
            data = self.cache.read(path)  # otra consulta pudo descargarla mientras esta esperaba
            if data:
                return data, True
            data = self._download(layer, year, z, x, y)
            self.cache.save(path, data)
            return data, False

    def _download(self, layer, year, z, x, y):
        from server.land_use_tiles import STATE_ID, TileError
        expired = False
        for attempt in range(3):
            template = self.tiles.template(STATE_ID, year, layer, refresh=expired)['tiles']
            expired = False
            try:
                with self.slots:
                    data = self.fetch(template.replace('{z}', str(z)).replace('{x}', str(x)).replace('{y}', str(y)))
                # PNG, o JPEG cuando la tesela no tiene zonas transparentes (Earth Engine elige el formato más pequeño).
                if data[:8] != PNG and data[:3] != JPEG:
                    raise ValueError('no es PNG ni JPEG')
                return data
            except HTTPError as exc:
                # 400/403/404: la dirección del mapa caducó en Earth Engine; se pide una nueva a MapBiomas.
                expired = exc.code in (400, 403, 404)
                print(f'[Teselas] {layer} {year} {z}/{x}/{y}: HTTP {exc.code} (intento {attempt + 1})', file=sys.stderr, flush=True)
                if attempt < 2: self.sleep(0 if expired else 1.0 + attempt); continue
                raise TileError(502, 'tesela_no_disponible', f'Earth Engine no entregó la tesela (HTTP {exc.code}).') from None
            except (URLError, TimeoutError, OSError, ValueError) as exc:
                print(f'[Teselas] {layer} {year} {z}/{x}/{y}: {exc} (intento {attempt + 1})', file=sys.stderr, flush=True)
                if attempt < 2: self.sleep(1.0 + attempt); continue
                raise TileError(502, 'tesela_no_disponible', 'No se pudo descargar la tesela de Earth Engine.') from None
