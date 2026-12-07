from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.fire_locations import FireError, FireLocations, centroid, fire_query


def square(x, y, d=0.01):
    return {'type': 'MultiPolygon', 'coordinates': [[[[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]]]]}


def feature(mun=110, veg='Bosque de pino', area=12.5, geom=None, cause='Agrícola'):
    return {'type': 'Feature', 'geometry': geom or square(-100.15, 19.1),
            'properties': {'CLAVEINC': '24-15-001', 'CLAVEMUN': mun, 'MUNICIPIO': 'Valle de Bravo', 'CAUSA': cause,
                           'FECHAINIC': '2024-03-04Z', 'TIPVEG': veg, 'AREA_HA': area}}


class FireLocationsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'data/municipios').mkdir(parents=True)
        shutil.copy(ROOT / 'data/municipios/catalogo.json', self.root / 'data/municipios/catalogo.json')
        self.urls = []

    def tearDown(self):
        self.tmp.cleanup()

    def service(self, features):
        def fetch(url):
            self.urls.append(url)
            return {'type': 'FeatureCollection', 'features': features}
        return FireLocations(self.root, fetch)

    def test_centroid_handles_holes_and_multipolygons(self):
        self.assertEqual(centroid({'type': 'Polygon', 'coordinates': [[[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]]]}), (1.0, 1.0))
        x, y = centroid({'type': 'Polygon', 'coordinates': [[[0, 0], [4, 0], [4, 4], [0, 4], [0, 0]], [[2, 0], [4, 0], [4, 4], [2, 4], [2, 0]]]})
        self.assertAlmostEqual(x, 1.0); self.assertAlmostEqual(y, 2.0)
        self.assertIsNone(centroid(None))

    def test_query_filters_by_municipality_and_state(self):
        q = parse_qs(urlsplit(fire_query(2024, '15110')).query)
        self.assertEqual(q['CQL_FILTER'], ["CLAVEINC LIKE '24-15-%' AND CLAVEMUN = 110"])
        self.assertEqual(q['srsName'], ['EPSG:4326'])
        self.assertIn('the_geom', q['propertyName'][0])
        self.assertEqual(parse_qs(urlsplit(fire_query(2024, '15')).query)['CQL_FILTER'], ["CLAVEINC LIKE '24-15-%'"])
        self.assertEqual(parse_qs(urlsplit(fire_query(2017, '15110')).query)['CQL_FILTER'], ["ClaveEdo = '15'"])

    def test_returns_only_forest_fires_in_the_period_and_caches(self):
        service = self.service([feature(), feature(veg='Pastizal inducido'), feature(mun=74), feature(area=0)])
        result = service.fires('15110', 2023, 2024)
        self.assertEqual(result['years'], [2024])
        self.assertEqual(len(result['fires']), 1)
        fire = result['fires'][0]
        self.assertEqual((fire['year'], fire['areaHa'], fire['cause'], fire['date'], fire['municipality']), (2024, 12.5, 'Agrícola', '2024-03-04', '15110'))
        self.assertAlmostEqual(fire['lon'], -100.145, places=4)
        service.fires('15110', 2023, 2024)
        self.assertEqual(len(self.urls), 1)  # segunda vez desde caché
        self.assertTrue((self.root / 'data/servidor/incendios/15110-2024.json').is_file())

    def test_years_without_layer_are_reported(self):
        result = self.service([]).fires('15', 2023, 2025)
        self.assertEqual(result['years'], [2024]); self.assertEqual(result['missingYears'], [2025])

    def test_points_outside_the_state_are_skipped(self):
        result = self.service([feature(geom=square(-90, 19))]).fires('15110', 2023, 2024)
        self.assertEqual(result['fires'], []); self.assertEqual(result['skipped'], 1)

    def test_errors(self):
        service = self.service([])
        with self.assertRaises(FireError) as e: service.fires('99999', 2020, 2024)
        self.assertEqual(e.exception.status, 422)
        with self.assertRaises(FireError): service.fires('15110', 2024, 2020)
        def fail(url): raise URLError('sin red')
        with self.assertRaises(FireError) as e: FireLocations(self.root, fail).fires('15110', 2023, 2024)
        self.assertEqual(e.exception.status, 502)


if __name__ == '__main__':
    unittest.main()
