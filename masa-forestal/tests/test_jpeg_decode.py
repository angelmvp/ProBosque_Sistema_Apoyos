"""Teselas JPEG de Earth Engine: las del centro del estado (sin zonas transparentes) llegan en JPEG, no en PNG.

tests/datos/tesela_ee_420.jpg.b64 es un mapa de clases MapBiomas de 256 × 256 (manchas y píxeles sueltos) codificado con
las MISMAS tablas de cuantización y submuestreo 4:2:0 que entrega Earth Engine; tesela_ee_420_clases.bin.z.b64 es la
clase real de cada píxel. tesela_ee_real_13_1832_3641.jpg.b64 es una tesela real de Earth Engine (cobertura 2019, norte
de Toluca): casi todo bosque (88) con parcelas agrícolas (19) y de pastizal (15).
"""
from pathlib import Path
import sys
import tempfile
import time
import base64
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from server.composite_tiles import CATEGORIES, CLASS_COLORS, FOREST, CompositeTiles, read_classes  # noqa: E402
from server.jpeg_decode import decode_jpeg  # noqa: E402
from server.tile_cache import WRITER, DiskCache  # noqa: E402

DATA = ROOT / 'tests' / 'datos'
read = lambda name: base64.b64decode((DATA / f'{name}.b64').read_text())  # en base64: así ninguna herramienta los «optimiza»
JPEG = read('tesela_ee_420.jpg')
TRUTH = zlib.decompress(read('tesela_ee_420_clases.bin.z'))


class JpegTest(unittest.TestCase):
    def test_estructura_como_earth_engine(self):
        width, height, planes, sub = decode_jpeg(JPEG)
        self.assertEqual((width, height, len(planes), sub), (256, 256, 3, (2, 2)))
        self.assertTrue(all(len(p) == 65536 for p in planes))

    def test_clases_casi_exactas(self):
        started = time.perf_counter()
        codes = read_classes(JPEG)
        elapsed = time.perf_counter() - started
        same = sum(a == b for a, b in zip(codes, TRUTH)) / 65536
        category = {c: k for k, _, cs in CATEGORIES for c in cs}
        same_cat = sum(category[a] == category[b] for a, b in zip(codes, TRUTH)) / 65536
        forest = sum((a in FOREST) == (b in FOREST) for a, b in zip(codes, TRUTH)) / 65536
        self.assertGreater(same, .98)      # clase exacta (incluye 3 % de píxeles sueltos de 30 m)
        self.assertGreater(same_cat, .98)  # categoría del mapa de uso de suelo
        self.assertGreater(forest, .995)   # bosque / no bosque (mapa de cambios)
        self.assertTrue(set(codes) <= set(CLASS_COLORS))
        self.assertLess(elapsed, 5)

    def test_tesela_real_de_earth_engine(self):
        codes = read_classes(read('tesela_ee_real_13_1832_3641.jpg'))
        counts = {c: codes.count(c) for c in set(codes)}
        self.assertGreater(counts[88], 63500); self.assertGreater(counts[19], 900); self.assertGreater(counts[15], 200)
        # Los bordes entre bosque y parcelas no se convierten en clases que no están (11, 45, 66, 21, 34…).
        self.assertLess(sum(n for c, n in counts.items() if c not in (88, 19, 15)), 60)

    def test_jpeg_danado_o_progresivo_da_error_claro(self):
        with self.assertRaises(ValueError):
            decode_jpeg(b'\x89PNG' + JPEG[4:])
        progressive = JPEG.replace(b'\xff\xc0', b'\xff\xc2', 1)
        with self.assertRaises(ValueError):
            decode_jpeg(progressive)

    def test_teselas_compuestas_desde_jpeg(self):
        class Tiles:
            def __init__(self, root): self.cache = DiskCache(Path(root) / 'teselas')
            def get(self, layer, year, z, x, y): return JPEG, True
        with tempfile.TemporaryDirectory() as tmp:
            comp = CompositeTiles(Tiles(tmp))
            uso = comp.land_use(2019, 10, 227, 456)
            cambios = comp.change(2019, 2025, 10, 227, 456)
            self.assertEqual(uso[:8], b'\x89PNG\r\n\x1a\n'); self.assertEqual(cambios[:8], b'\x89PNG\r\n\x1a\n')
            WRITER.flush()


if __name__ == '__main__':
    unittest.main()
