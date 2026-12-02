import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from server.cartography import LEAVES, FOREST, land_use_legend, read
from server.state_reference import load_state_reference
from server.state_history import state_record


class UsoSueloTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reference = load_state_reference(ROOT / 'data/mapbiomas-edomex', ROOT / 'data/municipios/catalogo.json', strict=True)
        cls.legend = land_use_legend(read(ROOT / 'data/mapbiomas-edomex/leyenda.json')['legend']['items'])

    def test_leyenda_completa_con_grupos(self):
        self.assertEqual({item['code'] for item in self.legend}, LEAVES)
        self.assertEqual({item['code'] for item in self.legend if item['group'] == 1}, FOREST)
        self.assertTrue(all(item['groupName'] and item['color'].startswith('#') for item in self.legend))

    def test_clases_conservan_superficie_y_bosque(self):
        for code, bundle in self.reference['municipalities'].items():
            for row in bundle['records']:
                land = row['landUseHa']
                self.assertEqual({int(k) for k in land}, LEAVES)
                self.assertAlmostEqual(math.fsum(land.values()), row['referenceAreaHa'], delta=0.01, msg=code)
                self.assertAlmostEqual(math.fsum(land[str(c)] for c in FOREST), row['observedForestHa'], places=6)

    def test_total_estatal_suma_uso_de_suelo(self):
        record = state_record(self.reference, self.reference['municipalities'], '2025')
        self.assertEqual(record['status'], 'cartografia_publica')
        self.assertAlmostEqual(math.fsum(record['landUseHa'].values()), record['referenceAreaHa'], delta=1)
        expected = math.fsum(b['records'][-1]['landUseHa']['24'] for b in self.reference['municipalities'].values())
        self.assertAlmostEqual(record['landUseHa']['24'], expected, places=6)


if __name__ == '__main__':
    unittest.main()
