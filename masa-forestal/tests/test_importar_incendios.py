import csv
from pathlib import Path
import sys
import unittest
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import importar_incendios_conafor as m


class ImportarIncendiosTest(unittest.TestCase):
    def setUp(self):
        self.index = m.municipality_index()

    def test_consulta_sin_geometria_y_filtrada_al_estado(self):
        q = parse_qs(urlsplit(m.query_url(2024)).query)
        self.assertEqual(q['CQL_FILTER'], ["CLAVEINC LIKE '24-15-%'"])
        self.assertNotIn('the_geom', q['propertyName'][0])
        self.assertEqual(parse_qs(urlsplit(m.query_url(2017)).query)['CQL_FILTER'], ["ClaveEdo = '15'"])
        self.assertEqual(sorted(m.LAYERS), list(range(2017, 2025)))

    def test_municipio_por_clave_o_por_nombre(self):
        self.assertEqual(m.resolve(63, 'Ocuilan', self.index), '15063')
        self.assertEqual(m.resolve(None, 'VALLE DE BRAVO', self.index), '15110')
        self.assertEqual(m.resolve(None, 'Acambay', self.index), '15001')      # nombre corto de 2017
        self.assertEqual(m.resolve(None, 'Atizapan', self.index), '15012')     # no confunde con Atizapán de Zaragoza
        self.assertIsNone(m.resolve(None, 'Municipio inexistente', self.index))

    def test_campos_de_distintos_anios(self):
        r17 = m.normalize({'ClaveInc': '17-15-0001', 'Municipio': 'Valle de Bravo', 'Causa': 'Fogatas', 'FechaInic': '2017-04-25T10:00:00Z',
                           'Tip_Veg': 'Bosque de Pino', 'Area_ha': 12.5, 'Arbor_ha': 1}, 2017, self.index)
        self.assertEqual((r17['cvegeo'], r17['fecha'], r17['area_ha'], r17['arbolado_ha']), ('15110', '2017-04-25', 12.5, 1.0))
        r24 = m.normalize({'CLAVEINC': '24-15-1180', 'CLAVEMUN': 63, 'MUNICIPIO': 'Ocuilan', 'CAUSA': 'Actividades agricolas',
                           'TIPVEG': 'Bosque de Encino', 'AREA_HA': 16.56}, 2024, self.index)
        self.assertEqual((r24['cvegeo'], r24['arbolado_ha']), ('15063', None))

    def test_agrupa_solo_vegetacion_forestal(self):
        rows = [m.normalize(p, 2024, self.index) for p in [
            {'CLAVEMUN': 110, 'CAUSA': 'Fogatas', 'TIPVEG': 'Bosque de Pino', 'AREA_HA': 10},
            {'CLAVEMUN': 110, 'CAUSA': 'Fogatas', 'TIPVEG': 'Selva Baja Caducifolia', 'AREA_HA': 5.5},
            {'CLAVEMUN': 110, 'CAUSA': 'Intencional', 'TIPVEG': 'Pastizal Inducido', 'AREA_HA': 100},
            {'CLAVEMUN': 110, 'CAUSA': 'Intencional', 'TIPVEG': 'Bosque de Oyamel', 'AREA_HA': 0},
            {'CLAVEMUN': 63, 'CAUSA': 'Intencional', 'TIPVEG': 'Bosque Mesófilo de Montaña', 'AREA_HA': 2}]]
        out = m.aggregate(rows)
        self.assertEqual([(r['municipio_cvegeo'], r['superficie_ha']) for r in out], [('15063', '2.00'), ('15110', '15.50')])
        self.assertIn('2 incendios en vegetación forestal', out[1]['fuente'])
        self.assertEqual(out[1]['observaciones'], 'Causas principales: Fogatas 2.')
        self.assertEqual(list(out[0]), m.CSV_FIELDS)

    def test_archivo_generado(self):
        path = ROOT / 'data/origenes/incendios-conafor.csv'
        if not path.is_file():
            self.skipTest('Sin archivo generado')
        with open(path, encoding='utf-8') as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(rows)
        for r in rows:
            self.assertIn(r['municipio_cvegeo'], self.index)
            self.assertTrue(2017 <= int(r['anio']) <= 2024)
            self.assertEqual(r['origen'], 'incendio')
            self.assertGreater(float(r['superficie_ha']), 0)
        self.assertEqual(len({(r['municipio_cvegeo'], r['anio']) for r in rows}), len(rows))


if __name__ == '__main__':
    unittest.main()
