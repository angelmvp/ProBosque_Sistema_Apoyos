from pathlib import Path
import sys
import unittest
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.mapbiomas_keys import LEGACY, MapBiomasKeys, pick_keys
from server.land_use_tiles import LandUseTiles

MANIFEST = ROOT / 'data/mapbiomas-edomex/manifest.json'
GOOD = 'https://earthengine.googleapis.com/v1/projects/mapbiomas/maps/398a1c014ccd0dae-a9e70a00d6d7/tiles/{z}/{x}/{y}'
# Respuesta real de /themes (diciembre de 2026), resumida.
THEMES = {'themes': [{'key': 'coverage-copy-w8f1s6', 'subthemes': [
    {'key': 'coverage-copy-w8f1s6_coverage-6r9buk', 'visibility': 'public'},
    {'key': 'coverage-copy-w8f1s6_coverage-6r9buk_stable-nbdg2s', 'visibility': 'public'},
    {'key': 'coverage-copy-w8f1s6_coverage-6r9buk_number_of_classes-l7nyz9', 'visibility': 'public'},
    {'key': 'coverage-copy-w8f1s6_coverage-6r9buk_transitions-0dirpk', 'visibility': 'public'}]}]}
LEGENDS = {'legends': [{'key': 'coverage-rzcej2'}]}


def platform(url):
    path = urlsplit(url).path
    if path.endswith('/themes'): return THEMES
    if path.endswith('/legends'): return LEGENDS
    raise AssertionError(url)

import server.land_use_tiles as _lut
_lut.LOG = False


class MapBiomasKeysTest(unittest.TestCase):
    def test_descubre_los_nombres_nuevos(self):
        keys = MapBiomasKeys(fetch=platform).get()
        self.assertEqual((keys['coverage'], keys['transitions'], keys['legend']),
                         ('coverage-copy-w8f1s6_coverage-6r9buk', 'coverage-copy-w8f1s6_coverage-6r9buk_transitions-0dirpk', 'coverage-rzcej2'))

    def test_reconoce_los_nombres_anteriores(self):
        legacy = [{'subthemes': [{'key': 'coverage_lclu'}, {'key': 'coverage_lclu_transitions'}]}]
        keys = pick_keys(legacy, lambda sub: [{'key': 'default'}])
        self.assertEqual((keys['coverage'], keys['transitions'], keys['legend']), ('coverage_lclu', 'coverage_lclu_transitions', 'default'))

    def test_sin_red_usa_los_ultimos_conocidos_y_guarda_unas_horas(self):
        now = [0.0]; calls = []
        def fetch(url):
            calls.append(url)
            if len(calls) > 2: raise URLError('sin red')
            return platform(url)
        keys = MapBiomasKeys(fetch=fetch, clock=lambda: now[0])
        first = keys.get(); keys.get(); self.assertEqual(len(calls), 2)
        now[0] += 7 * 3600
        self.assertEqual(keys.get(), first)  # sin red: conserva los anteriores
        self.assertEqual(MapBiomasKeys(fetch=lambda url: (_ for _ in ()).throw(URLError('x'))).get()['coverage'], LEGACY['coverage'])

    def test_si_mapbiomas_rechaza_se_redescubren_y_se_reintenta(self):
        keys = MapBiomasKeys.static({'coverage': 'viejo', 'transitions': 'viejo_t', 'legend': 'default'})
        fresh = {'coverage': 'nuevo', 'transitions': 'nuevo_t', 'legend': 'ley'}
        keys.get = lambda refresh=False: dict(fresh if refresh else {'coverage': 'viejo', 'transitions': 'viejo_t', 'legend': 'default'})
        urls = []
        def fetch(url):
            urls.append(url)
            if 'viejo' in url: raise HTTPError(url, 404, 'Subtheme not found', None, None)
            return {'url': GOOD}
        result = LandUseTiles(MANIFEST, fetch=fetch, keys=keys).template('15110', '2024')
        self.assertEqual(result['tiles'], GOOD)
        q = parse_qs(urlsplit(urls[-1]).query)
        self.assertEqual((q['subthemeKey'], q['legendKey']), (['nuevo'], ['ley']))


if __name__ == '__main__':
    unittest.main()
