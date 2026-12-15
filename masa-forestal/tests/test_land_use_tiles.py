from pathlib import Path
import sys
import unittest
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.land_use_tiles import LandUseTiles, TileError, build_query
from server.cartography import FOREST, LEAVES

MANIFEST = ROOT / 'data/mapbiomas-edomex/manifest.json'
GOOD = 'https://earthengine.googleapis.com/v1/projects/mapbiomas/maps/398a1c014ccd0dae-a9e70a00d6d7/tiles/{z}/{x}/{y}'

import server.land_use_tiles as _lut
_lut.LOG = False


class LandUseTilesTest(unittest.TestCase):
    def test_consulta_por_municipio_y_anio(self):
        query = parse_qs(urlsplit(build_query('37-3-684', 2025)).query, keep_blank_values=True)
        self.assertEqual(query['territoryId'], ['37-3-684'])
        self.assertEqual(query['tenantId'], ['mapbiomas'])
        self.assertEqual(query['year'], ['2025'])
        self.assertEqual({int(v) for v in query['pixelValue']}, LEAVES)

    def test_sin_internet_entrega_el_ultimo_mapa_guardado(self):
        now, fallo = [1000.0], [False]
        def fetch(url):
            if fallo[0]: raise URLError('sin red')
            return {'url': GOOD}
        tiles = LandUseTiles(MANIFEST, fetch=fetch, clock=lambda: now[0], sleep=lambda s: None) \
            if 'sleep' in LandUseTiles.__init__.__code__.co_varnames else LandUseTiles(MANIFEST, fetch=fetch, clock=lambda: now[0])
        tiles.sleep = lambda s: None
        self.assertEqual(tiles.template('15110', '2025')['tiles'], GOOD)
        now[0] += 4 * 3600
        fallo[0] = True
        viejo = tiles.template('15110', '2025')
        self.assertTrue(viejo['stale'])
        self.assertEqual(viejo['tiles'], GOOD)
        with self.assertRaises(TileError):
            tiles.template('15', '2025')

    def test_plantilla_valida_y_cache(self):
        calls, now = [], [1000.0]
        tiles = LandUseTiles(MANIFEST, fetch=lambda url: calls.append(url) or {'url': GOOD}, clock=lambda: now[0])
        self.assertEqual(len(tiles.index), 126)
        tiles.template('15', '2025')
        self.assertIn('territoryId=37-2-15', calls[-1])
        result = tiles.template('15110', '2025')
        self.assertEqual(result['tiles'], GOOD)
        self.assertIn('territoryId=37-3-684', calls[1])
        tiles.template('15110', '2025')
        self.assertEqual(len(calls), 2)
        now[0] += 4 * 3600
        tiles.template('15110', '2025')
        self.assertEqual(len(calls), 3)

    def test_rechaza_entradas_y_respuestas_invalidas(self):
        tiles = LandUseTiles(MANIFEST, fetch=lambda url: {'url': 'https://otro.example.com/{z}/{x}/{y}'})
        for municipality, year in [('99999', '2025'), ('15110', '2010'), ('15110', '2026'), ('15110', 'x')]:
            with self.assertRaises(TileError) as ctx:
                tiles.template(municipality, year)
            self.assertEqual(ctx.exception.status, 422)
        with self.assertRaises(TileError) as ctx:
            tiles.template('15110', '2025')
        self.assertEqual(ctx.exception.code, 'mapbiomas_respuesta')

    def test_capa_de_bosque_solo_clases_forestales(self):
        calls = []
        tiles = LandUseTiles(MANIFEST, fetch=lambda url: calls.append(url) or {'url': GOOD})
        result = tiles.template('15110', '2024', 'bosque')
        self.assertEqual(result['layer'], 'bosque')
        self.assertEqual({int(v) for v in parse_qs(urlsplit(calls[-1]).query)['pixelValue']}, FOREST)
        tiles.template('15110', '2024')  # la capa completa se guarda aparte
        self.assertEqual(len(calls), 2)
        with self.assertRaises(TileError) as ctx:
            tiles.template('15110', '2024', 'otra')
        self.assertEqual(ctx.exception.status, 422)

    def test_categorias_cubren_todas_las_clases_una_vez(self):
        from server.land_use_tiles import CATEGORIES
        codes = [c for cat in CATEGORIES.values() for c in cat]
        self.assertEqual(sorted(codes), sorted(LEAVES))
        calls = []
        LandUseTiles(MANIFEST, fetch=lambda url: calls.append(url) or {'url': GOOD}).template('15110', '2024', 'cat-ganadero')
        self.assertEqual(parse_qs(urlsplit(calls[-1]).query)['pixelValue'], ['15'])

    def test_reintenta_si_mapbiomas_esta_saturado_o_tarda(self):
        from urllib.error import HTTPError
        errors = [HTTPError('u', 429, 'Too Many Requests', None, None), TimeoutError()]
        def fetch(url):
            if errors: raise errors.pop(0)
            return {'url': GOOD}
        waits = []
        result = LandUseTiles(MANIFEST, fetch=fetch, sleep=waits.append).template('15', '2018', 'cat-forestal')
        self.assertEqual(result['tiles'], GOOD); self.assertEqual(len(waits), 2)
        def always(url): raise TimeoutError()
        with self.assertRaises(TileError) as ctx:
            LandUseTiles(MANIFEST, fetch=always, sleep=lambda s: None).template('15', '2018')
        self.assertEqual(ctx.exception.code, 'mapbiomas_demora')

    def test_consultas_simultaneas_del_mismo_mapa_se_hacen_una_vez(self):
        import threading, time as t
        calls = []
        def fetch(url):
            calls.append(url); t.sleep(.2); return {'url': GOOD}
        tiles = LandUseTiles(MANIFEST, fetch=fetch)
        threads = [threading.Thread(target=tiles.template, args=('15', '2018', 'cat-agua')) for _ in range(5)]
        for th in threads: th.start()
        for th in threads: th.join()
        self.assertEqual(len(calls), 1)

    def test_capas_de_grupos_de_clases(self):
        from server.land_use_tiles import layer_codes
        self.assertEqual(layer_codes('clases-19.21.36'), {19, 21, 36})
        for bad in ['clases-36.19', 'clases-19.19', 'clases-2', 'clases-', 'clases-19;x']:
            self.assertIsNone(layer_codes(bad))
        calls = []
        LandUseTiles(MANIFEST, fetch=lambda url: calls.append(url) or {'url': GOOD}).template('15110', '2024', 'clases-25.27')
        self.assertEqual(parse_qs(urlsplit(calls[-1]).query)['pixelValue'], ['25', '27'])
        with self.assertRaises(TileError):
            LandUseTiles(MANIFEST, fetch=lambda url: {'url': GOOD}).template('15110', '2024', 'clases-1')

    def test_sin_conexion(self):
        def offline(url):
            raise URLError('sin red')
        with self.assertRaises(TileError) as ctx:
            LandUseTiles(MANIFEST, fetch=offline).template('15110', '2024')
        self.assertEqual((ctx.exception.status, ctx.exception.code), (502, 'mapbiomas_sin_conexion'))


if __name__ == '__main__':
    unittest.main()
