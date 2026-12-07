from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.change_origins import ChangeOrigins, OriginError, build_query, validate_transitions


def sample(start=2017, end=2025, items=None):
    items = items if items is not None else [
        {'fromPixelValue': 88, 'toPixelValue': 19, 'value': 374.3}, {'fromPixelValue': 19, 'toPixelValue': 88, 'value': 711.9},
        {'fromPixelValue': 88, 'toPixelValue': 24, 'value': 53.1}, {'fromPixelValue': 15, 'toPixelValue': 89, 'value': 0}]
    return {'unit': 'ha', 'statMethod': 'sum', 'territoryAreaHa': 40061.03, 'statistic': [{'year': [start, end], 'total': 1, 'items': items}]}


class ChangeOriginsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'data/mapbiomas-edomex').mkdir(parents=True)
        shutil.copy(ROOT / 'data/mapbiomas-edomex/manifest.json', self.root / 'data/mapbiomas-edomex/manifest.json')

    def tearDown(self):
        self.tmp.cleanup()

    def test_consulta(self):
        q = parse_qs(urlsplit(build_query('37-3-684', 2017, 2025)).query)
        self.assertEqual(q['year'], ['2017', '2025'])
        self.assertEqual(q['territoryId'], ['37-3-684'])
        self.assertEqual(len(q['fromPixelValue']), 17)

    def test_valida_y_guarda_en_disco(self):
        calls = []
        origins = ChangeOrigins(self.root, fetch=lambda url: calls.append(url) or sample())
        first = origins.transitions('15110', '2017', '2025')
        self.assertFalse(first['cached'])
        self.assertEqual(len(first['items']), 3)  # la transición de 0 ha se descarta
        second = ChangeOrigins(self.root, fetch=lambda url: self.fail('no debe consultar de nuevo')).transitions('15110', 2017, 2025)
        self.assertTrue(second['cached'])
        self.assertEqual(second['items'], first['items'])
        self.assertIn('territoryId=37-2-15', build_query(origins.index['15'], 2017, 2025))

    def test_rechaza_respuestas_invalidas(self):
        for bad in [sample(2018, 2025), sample(items=[{'fromPixelValue': 88, 'toPixelValue': 88, 'value': 1}]),
                    sample(items=[{'fromPixelValue': 999, 'toPixelValue': 19, 'value': 1}]),
                    sample(items=[{'fromPixelValue': 88, 'toPixelValue': 19, 'value': -1}]),
                    sample(items=[{'fromPixelValue': 88, 'toPixelValue': 19, 'value': 50000}]), {'unit': 'km2'}]:
            with self.assertRaises(OriginError) as ctx:
                ChangeOrigins(self.root, fetch=lambda url, bad=bad: bad).transitions('15110', 2017, 2025)
            self.assertEqual(ctx.exception.code, 'mapbiomas_respuesta')

    def test_parametros_y_conexion(self):
        origins = ChangeOrigins(self.root, fetch=lambda url: (_ for _ in ()).throw(URLError('sin red')))
        for args in [('99999', 2017, 2025), ('15110', 2025, 2017), ('15110', 2017, 2017), ('15110', 2010, 2025), ('15110', 2017, 2026)]:
            with self.assertRaises(OriginError) as ctx:
                origins.transitions(*args)
            self.assertEqual(ctx.exception.status, 422)
        with self.assertRaises(OriginError) as ctx:
            origins.transitions('15110', 2017, 2025)
        self.assertEqual(ctx.exception.code, 'mapbiomas_sin_conexion')

    def test_registros_de_incidentes(self):
        origins = ChangeOrigins(self.root, fetch=lambda url: sample())
        self.assertEqual(origins.incidents('15110', 2017, 2025), {'available': False, 'files': [], 'rows': [], 'invalidRows': 0})
        path = self.root / 'data/origenes'
        path.mkdir(parents=True)
        (path / 'registros.csv').write_text(
            'municipio_cvegeo,anio,origen,superficie_ha,fuente,observaciones\n'
            '15110,2021,incendio,12.5,PROBOSQUE,Paraje X\n'
            '15110,2017,tala,3,PROBOSQUE,fuera del periodo (año inicial)\n'
            '15110,2024,volcan,1,X,origen no válido\n'
            '15001,2022,tala,,CONAFOR,\n', encoding='utf-8')
        result = origins.incidents('15110', 2017, 2025)
        self.assertEqual(result['invalidRows'], 1)
        self.assertEqual([(r['year'], r['origin'], r['areaHa']) for r in result['rows']], [(2021, 'incendio', 12.5)])
        self.assertEqual(len(origins.incidents('15', 2017, 2025)['rows']), 2)
        (path / 'registros.csv').write_text('a,b\n1,2\n', encoding='utf-8')
        with self.assertRaises(OriginError):
            origins.incidents('15110', 2017, 2025)


    def test_incendios_conafor_y_registros_juntos(self):
        path = self.root / 'data/origenes'
        path.mkdir(parents=True)
        header = 'municipio_cvegeo,anio,origen,superficie_ha,fuente,observaciones\n'
        (path / 'incendios-conafor.csv').write_text(header + '15110,2021,incendio,1305.10,CONAFOR 2021,Causas\n15110,2016,incendio,3,CONAFOR,fuera\n', encoding='utf-8')
        (path / 'registros.csv').write_text(header + '15110,2022,tala,4,PROBOSQUE,\n', encoding='utf-8')
        result = ChangeOrigins(self.root, fetch=lambda url: sample()).incidents('15110', 2017, 2025)
        self.assertEqual(result['files'], ['registros.csv', 'incendios-conafor.csv'])
        self.assertEqual([(r['year'], r['origin'], r['file']) for r in result['rows']],
                         [(2021, 'incendio', 'incendios-conafor.csv'), (2022, 'tala', 'registros.csv')])


if __name__ == '__main__':
    unittest.main()
