from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.tile_cache import WRITER
from server.vegetation_map import CLASSES, VegetationError, VegetationMap, decode_png, getmap, sld, tiles_for_bounds


def png(w, h, pixel, palette=False):
    chunk = lambda k, d: struct.pack('>I', len(d)) + k + d + struct.pack('>I', zlib.crc32(k + d) & 0xffffffff)
    raw = b''.join(b'\x00' + bytes(sum((pixel(i, j) for i in range(w)), ())) for j in range(h))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


PINO, ENCINO = (0x00, 0xb8, 0x94, 255), (0xf2, 0xa6, 0x00, 255)


class VegetationMapTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)
        (self.root / 'data/municipios').mkdir(parents=True)
        shutil.copy(ROOT / 'data/municipios/municipios-wgs84.geojson', self.root / 'data/municipios/')
        self.calls = []

    def tearDown(self):
        WRITER.flush()  # espera las escrituras en segundo plano antes de borrar la carpeta temporal
        self.tmp.cleanup()

    def service(self, image=None):
        def fetch(url):
            self.calls.append(url)
            return image or png(256, 256, lambda i, j: PINO if i < 128 else ENCINO)
        return VegetationMap(self.root, fetch)

    def test_sld_usa_la_paleta_y_los_tipos(self):
        style = sld(['pino', 'tascate'])
        self.assertIn('Bosque de pino<', style); self.assertIn('Bosque de táscate', style); self.assertIn('#6a4ce2', style)
        self.assertNotIn('Bosque de encino<', style)
        q = parse_qs(urlsplit(getmap((-100, 19, -99.9, 19.1), 256, 256)).query)
        self.assertEqual((q['srs'], q['layers'], q['width']), (['EPSG:4326'], ['geonode:mexico_usyv_geo'], ['256']))

    def test_decodifica_png_con_filtros(self):
        w, h, rows = decode_png(png(4, 3, lambda i, j: (i * 10, j * 20, 5, 255)))
        self.assertEqual((w, h, rows[2][3]), (4, 3, (30, 40, 5, 255)))

    def test_resumen_por_municipio_y_cache(self):
        service = self.service()
        result = service.summary('15110')
        shares = {c['key']: c['pct'] for c in result['classes']}
        self.assertAlmostEqual(shares['pino'] + shares['encino'], 100, delta=.1)
        self.assertGreater(shares['pino'], 30); self.assertGreater(shares['encino'], 30)
        self.assertEqual(len(self.calls), len(tiles_for_bounds((-100.2643, 19.0787, -99.9593, 19.2911))))
        n = len(self.calls); service.summary('15110'); self.assertEqual(len(self.calls), n)  # desde caché
        service.tile(12, 907, 1824, ''); self.assertEqual(len(self.calls), n)  # la tesela ya estaba guardada

    def test_teselas_validas_y_errores(self):
        service = self.service()
        with self.assertRaises(VegetationError) as e: service.tile(9, 0, 0, '')
        self.assertEqual(e.exception.status, 422)
        with self.assertRaises(VegetationError): service.summary('99999')
        def offline(url): raise URLError('sin red')
        with self.assertRaises(VegetationError) as e: VegetationMap(self.root, offline).summary('15110')
        self.assertEqual(e.exception.status, 502)
        with self.assertRaises(VegetationError) as e: VegetationMap(self.root, lambda url: b'<xml/>').tile(12, 907, 1824, '')
        self.assertEqual(e.exception.status, 502)

    def test_clases_con_colores_distintos(self):
        self.assertEqual(len({c[3] for c in CLASSES}), len(CLASSES))


if __name__ == '__main__':
    unittest.main()
