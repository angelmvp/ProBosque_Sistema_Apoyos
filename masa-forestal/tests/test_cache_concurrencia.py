"""Pruebas de concurrencia de la caché de teselas, incluida la regla de Windows: no se puede reemplazar un
archivo mientras otra consulta lo tiene abierto (PermissionError). Eso dejaba partes del mapa vacías."""
from http.client import HTTPConnection
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import threading
import time
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server.land_use_tiles as lut
lut.LOG = False
import server.tile_cache as tc
from server.composite_tiles import CLASS_COLORS, CompositeTiles, rgb
from server.tile_cache import WRITER, DiskCache, MapTileCache


def coverage_png(seed):
    chunk = lambda k, b: struct.pack('>I', len(b)) + k + b + struct.pack('>I', zlib.crc32(k + b) & 0xffffffff)
    codes = [88, 19, 15, 24, 66]
    row = lambda y: b'\x00' + b''.join(bytes(rgb(CLASS_COLORS[codes[(x + y + seed) % 5]])) + b'\xff' for x in range(256))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 256, 256, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(b''.join(row(y) for y in range(256)))) + chunk(b'IEND', b'')


class FakeTemplates:
    def template(self, municipality, year, layer, refresh=False):
        return {'tiles': f'https://ee.example/{layer}/{year}/{{z}}/{{x}}/{{y}}'}


class WindowsLikeFiles:
    """Imita Windows: os.replace falla si el destino está abierto por una lectura en curso."""
    def __init__(self):
        self.open_paths = set(); self.lock = threading.Lock(); self.denied = 0
        self.real_replace, self.real_read = os.replace, DiskCache.read
    def __enter__(self):
        files = self
        def replace(src, dst):
            with files.lock:
                if str(dst) in files.open_paths:
                    files.denied += 1
                    raise PermissionError(13, 'El proceso no tiene acceso al archivo porque está siendo utilizado por otro proceso', str(dst))
            return files.real_replace(src, dst)
        def read(cache, path):
            with files.lock: files.open_paths.add(str(path))
            try:
                time.sleep(.002)  # lectura lenta: más oportunidades de choque
                return files.real_read(cache, path)
            finally:
                with files.lock: files.open_paths.discard(str(path))
        tc.os.replace = replace; DiskCache.read = read
        return self
    def __exit__(self, *exc):
        tc.os.replace = self.real_replace; DiskCache.read = self.real_read


class CacheConcurrencyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        self.downloads = []; self.lock = threading.Lock()

    def tearDown(self):
        WRITER.flush()  # espera las escrituras en segundo plano antes de borrar la carpeta temporal
        self.tmp.cleanup()

    def fetch(self, url):
        with self.lock: self.downloads.append(url)
        time.sleep(.01)  # demora de red
        year = int(url.split('/')[-4]); return coverage_png(year % 5)

    def test_escritura_fallida_no_rompe_la_respuesta(self):
        cache = DiskCache(self.root / 'c')
        with WindowsLikeFiles() as files:
            p = cache.path('a.png'); cache.write(p, b'uno')
            files.open_paths.add(str(p))
            cache.write(p, b'dos')  # Windows lo impide: no debe lanzar error
        self.assertEqual(p.read_bytes(), b'uno'); self.assertFalse(list((self.root / 'c').glob('*.tmp')))

    def test_misma_tesela_pedida_a_la_vez_se_descarga_una_vez(self):
        cache = MapTileCache(self.root, FakeTemplates(), fetch=self.fetch)
        with ThreadPoolExecutor(16) as pool:
            results = list(pool.map(lambda _: cache.get('cobertura', 2018, 10, 228, 454)[0], range(40)))
        self.assertEqual(len(set(results)), 1); self.assertEqual(len(self.downloads), 1)

    def test_comparacion_completa_en_paralelo_con_reglas_de_windows(self):
        """Uso de suelo de dos años y cambios a la vez (comparten teselas de cobertura), 6 a 16 consultas simultáneas."""
        comp = CompositeTiles(MapTileCache(self.root, FakeTemplates(), fetch=self.fetch))
        tiles = [(10, x, y) for x in range(225, 232) for y in range(453, 459)]
        jobs = [('uso', 2018, t) for t in tiles] + [('uso', 2021, t) for t in tiles] + [('cambios', None, t) for t in tiles]
        def run(job):
            kind, year, (z, x, y) = job
            return comp.land_use(year, z, x, y) if kind == 'uso' else comp.change(2018, 2021, z, x, y)
        with WindowsLikeFiles() as files:
            for workers in (6, 16):
                with ThreadPoolExecutor(workers) as pool:
                    results = list(pool.map(run, jobs * 2))  # cada imagen se pide dos veces, como al acercar y volver
                self.assertTrue(all(r and r[:8] == b'\x89PNG\r\n\x1a\n' for r in results))
        self.assertEqual(len(self.downloads), 2 * len(tiles))  # una descarga por tesela de cobertura y año

    def test_servidor_http_entrega_todas_las_partes(self):
        from server.http_server import LocalServer
        from server.service import ForestService
        service = ForestService.__new__(ForestService)  # solo se usan las rutas de teselas
        server = LocalServer.__new__(LocalServer)
        import http.server as hs
        hs.ThreadingHTTPServer.__init__(server, ('127.0.0.1', 0), __import__('server.http_server', fromlist=['Handler']).Handler)
        server.static = ROOT / 'web/prototipo/dist'; server.gzip_cache = {}; server.service = service
        server.map_tiles = MapTileCache(self.root, FakeTemplates(), fetch=self.fetch)
        server.composite = CompositeTiles(server.map_tiles)
        thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': .02}, daemon=True); thread.start()
        try:
            port = server.server_address[1]
            def get(path):
                conn = HTTPConnection('127.0.0.1', port, timeout=20); conn.request('GET', path, headers={'Host': f'127.0.0.1:{port}'})
                r = conn.getresponse(); body = r.read(); conn.close(); return r.status, body
            paths = [f'/api/teselas/{k}/{x}/{y}.png' for k in ('uso/2018/10', 'uso/2021/10', 'cambios/2018-2021/10') for x in range(225, 232) for y in range(453, 459)]
            with WindowsLikeFiles():
                with ThreadPoolExecutor(6) as pool:  # el navegador hace 6 a la vez
                    statuses = list(pool.map(get, paths))
            self.assertEqual({s for s, _ in statuses}, {200}, [s for s, _ in statuses if s != 200][:5])
        finally:
            server.shutdown(); server.server_close()


if __name__ == '__main__':
    unittest.main()
