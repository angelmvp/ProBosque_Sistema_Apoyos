from pathlib import Path
import os
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import server.land_use_tiles as lut
lut.LOG = False
from server.land_use_tiles import TileError
from server.tile_cache import WRITER, DiskCache, MapTileCache, valid_tile

PNG = b'\x89PNG\r\n\x1a\n' + b'x' * 100


class FakeTiles:
    def __init__(self):
        self.calls = []
    def template(self, municipality, year, layer, refresh=False):
        self.calls.append((municipality, year, layer, refresh))
        return {'tiles': f'https://ee.example/{layer}/{year}/{len(self.calls)}/{{z}}/{{x}}/{{y}}'}


class TileCacheTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.root = Path(self.tmp.name)

    def tearDown(self):
        WRITER.flush()  # espera las escrituras en segundo plano antes de borrar la carpeta temporal
        self.tmp.cleanup()

    def test_guarda_y_reutiliza_con_el_mapa_del_estado(self):
        urls = []; tiles = FakeTiles()
        cache = MapTileCache(self.root, tiles, fetch=lambda u: urls.append(u) or PNG)
        self.assertEqual(cache.get('cat-forestal', '2018', '12', '907', '1824'), (PNG, False))
        self.assertEqual(cache.get('cat-forestal', '2018', '12', '907', '1824'), (PNG, True))
        self.assertEqual(len(urls), 1)
        self.assertEqual(tiles.calls[0][0], '15')  # plantilla de todo el estado: la comparten los municipios
        WRITER.flush()  # la escritura en disco va en segundo plano
        self.assertTrue((self.root / 'data/servidor/teselas/cat-forestal/2018/12/907/1824.png').is_file())

    def test_direccion_caducada_se_renueva(self):
        tiles = FakeTiles(); seen = []
        def fetch(url):
            seen.append(url)
            if len(seen) == 1: raise HTTPError(url, 404, 'gone', None, None)
            return PNG
        data, _ = MapTileCache(self.root, tiles, fetch=fetch, sleep=lambda s: None).get('bosque', 2020, 12, 907, 1824)
        self.assertEqual(data, PNG); self.assertTrue(tiles.calls[1][3])  # segunda plantilla pedida con refresh

    def test_rechaza_teselas_invalidas_o_fuera_del_estado(self):
        cache = MapTileCache(self.root, FakeTiles(), fetch=lambda u: PNG)
        for args in [('otra', 2020, 12, 907, 1824), ('bosque', 1990, 12, 907, 1824), ('bosque', 2020, 12, 0, 0), ('bosque', 2020, 20, 1, 1), ('bosque', 2020, 'a', 1, 1)]:
            with self.assertRaises(TileError): cache.get(*args)
        self.assertIsNone(valid_tile(9, 0, 0)); self.assertEqual(valid_tile('12', '907', '1824'), (12, 907, 1824))
        with self.assertRaises(TileError):
            MapTileCache(self.root, FakeTiles(), fetch=lambda u: b'<html>', sleep=lambda s: None).get('bosque', 2020, 12, 907, 1824)

    def test_tope_de_tamano_descarta_lo_menos_usado(self):
        cache = DiskCache(self.root / 'c', max_bytes=1000)
        paths = []
        for i in range(12):
            p = cache.path('a', f'{i}.png'); cache.write(p, b'x' * 100); os.utime(p, (i, i)); paths.append(p)
        stats = cache.stats()
        self.assertLessEqual(stats['bytes'], 1000)
        self.assertFalse(paths[0].exists()); self.assertTrue(paths[-1].exists())  # sale lo más antiguo


if __name__ == '__main__':
    unittest.main()
