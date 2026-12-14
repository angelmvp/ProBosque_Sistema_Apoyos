from pathlib import Path
import re
import struct
import sys
import tempfile
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server.land_use_tiles as lut
lut.LOG = False
from server.composite_tiles import CATEGORIES, CHANGE_IDS, CLASS_COLORS, GAIN, LOSS, CompositeTiles, change_indices, palette_png, read_classes, rgb
from server.tile_cache import WRITER, DiskCache

DOMAIN = (ROOT / 'web/prototipo/dist/domain.js').read_text(encoding='utf-8')


def coverage_png(codes):
    """Tesela de cobertura como las de Earth Engine: RGBA sin filtro, colores exactos de la leyenda."""
    chunk = lambda k, b: struct.pack('>I', len(b)) + k + b + struct.pack('>I', zlib.crc32(k + b) & 0xffffffff)
    px = lambda c: bytes(rgb(CLASS_COLORS[c])) + b'\xff' if c else b'\x00\x00\x00\x00'
    raw = b''.join(b'\x00' + b''.join(px(codes[y * 256 + x]) for x in range(256)) for y in range(256))
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 256, 256, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')


def decode_palette(png):
    pos, idat = 8, b''
    while pos < len(png):
        l, k = struct.unpack('>I4s', png[pos:pos + 8]); body = png[pos + 8:pos + 8 + l]; pos += 12 + l
        if k == b'IDAT': idat += body
    raw = zlib.decompress(idat)
    return bytes(b for y in range(256) for b in raw[y * 257 + 1:(y + 1) * 257])


class FakeMapTiles:
    def __init__(self, root, years):
        self.years = years; self.calls = 0
        self.cache = DiskCache(Path(root) / 'teselas')
    def get(self, layer, year, z, x, y):
        self.calls += 1
        return coverage_png(self.years[int(year)]), True


class CompositeTest(unittest.TestCase):
    def test_colores_y_grupos_coinciden_con_la_pagina(self):
        for key, color, codes in CATEGORIES:
            self.assertRegex(DOMAIN, rf"key: '{key}'[^}}]*codes: \[{', '.join(map(str, codes))}\], color: '{color}'")
        for kind, groups in (('perdida', LOSS), ('ganancia', GAIN)):
            for key, codes, color in groups:
                self.assertIn(f"'{kind}:{key}': '{color}'", DOMAIN)
                self.assertRegex(DOMAIN, rf"\{{ key: '{key}', codes: \[{', '.join(map(str, codes))}\]")
        self.assertIn("stable: '#cfe0cf'", (ROOT / 'web/prototipo/dist/app.js').read_text(encoding='utf-8'))

    def test_lee_clases_de_la_tesela(self):
        codes = [0] * 65536; codes[0] = 88; codes[1] = 15; codes[300] = 24
        out = read_classes(coverage_png(codes))
        self.assertEqual((out[0], out[1], out[300], out[2]), (88, 15, 24, 0))

    def test_cambios_por_origen(self):
        before = bytearray(65536); after = bytearray(65536)
        before[0], after[0] = 88, 88          # bosque sin cambio
        before[10], after[10] = 88, 19        # pérdida por expansión agrícola
        before[20], after[20] = 15, 89        # ganancia en terreno agropecuario
        before[30], after[30] = 19, 15        # sin bosque en ambos años
        idx = change_indices(before, after)
        self.assertEqual(idx[0], 1); self.assertEqual(idx[10] - 1, CHANGE_IDS.index('perdida:agricola'))
        self.assertEqual(idx[20] - 1, CHANGE_IDS.index('ganancia:recuperacion_agropecuaria')); self.assertEqual(idx[30], 0)
        self.assertEqual(change_indices(before, after, {'perdida:agricola'})[10], 0)
        grown = change_indices(before, after, grow=True)
        self.assertEqual(grown[11], grown[10]); self.assertEqual(grown[256 + 10], grown[10])  # parche de 3 × 3

    def test_teselas_compuestas_se_guardan(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = [0] * 65536; b = [0] * 65536
            a[5] = 88; b[5] = 24; a[6] = 66; b[6] = 66
            tiles = FakeMapTiles(tmp, {2017: a, 2024: b})
            comp = CompositeTiles(tiles)
            png = comp.change(2017, 2024, 12, 907, 1824)
            self.assertEqual(decode_palette(png)[5] - 1, CHANGE_IDS.index('perdida:urbano'))
            calls = tiles.calls; comp.change(2017, 2024, 12, 907, 1824); self.assertEqual(tiles.calls, calls)  # desde memoria
            uso = decode_palette(comp.land_use(2024, 12, 907, 1824))
            self.assertEqual(uso[5], [c[0] for c in CATEGORIES].index('urbano') + 1)
            self.assertEqual(decode_palette(comp.land_use(2024, 12, 907, 1824, {'urbano'}))[5], 0)
            self.assertLess(len(png), 2000)
            WRITER.flush()  # la escritura en disco va en segundo plano: al terminar, la tesela queda guardada
            self.assertTrue(any((Path(tmp) / 'teselas' / '_compuestas').rglob('*.png')))
            fresh = CompositeTiles(tiles); calls = tiles.calls
            self.assertEqual(fresh.change(2017, 2024, 12, 907, 1824), png); self.assertEqual(tiles.calls, calls)  # desde disco


if __name__ == '__main__':
    unittest.main()
