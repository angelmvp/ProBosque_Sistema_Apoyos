from copy import deepcopy
from pathlib import Path
import math
import tempfile
import unittest

from server.service import APIError, ForestService
from server.state_history import state_record
from server.state_reference import load_state_reference

ROOT = Path(__file__).resolve().parents[1]


class StateHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_state_reference(ROOT / 'data/mapbiomas-edomex', ROOT / 'data/municipios/catalogo.json', strict=True)
        cls.codes = sorted(cls.bundle['municipalities'])

    def test_total_and_change_match_all_125_municipalities_without_credentials(self):
        with tempfile.TemporaryDirectory() as temp:
            service = ForestService(database=Path(temp)/'history.sqlite3', reference_data=self.bundle, credentials_ready=False)
            try:
                result = service.history({'municipality':'15','frequency':'anual','from':'2017','to':'2025'})
                self.assertFalse(result['processingSupported'])
                self.assertFalse(result['forestValidated'])
                self.assertEqual(len(result['rows']), 9)
                for row in result['rows']:
                    expected = math.fsum(service.record(code, row['period'])['forestHa'] for code in self.codes)
                    prior = math.fsum(service.record(code, row['reference'])['forestHa'] for code in self.codes)
                    self.assertAlmostEqual(row['forestHa'], expected)
                    self.assertAlmostEqual(row['change']['ha'], expected-prior)
                    self.assertAlmostEqual(row['change']['pct'], 100*(expected-prior)/prior)
                    self.assertEqual(row['includedMunicipalities'], 125)
                    self.assertAlmostEqual(row['forestHa'], sum(c['ha'] for c in row['forestClasses']))
                # A state history read must never create 125 live CDSE jobs.
                with self.assertRaises(APIError):
                    service.start({'municipality':'15','frequency':'anual','from':'2025','to':'2025'})
                self.assertEqual(service.operational_status()['pendingJobs'], 0)
            finally:
                service.close()

    def test_missing_invalid_and_mixed_sources_never_become_a_partial_total(self):
        for kind in ('missing', 'invalid', 'source', 'geometry', 'duplicate'):
            bundle = deepcopy(self.bundle)
            rows = bundle['municipalities']['15106']['records']
            row = next(r for r in rows if r['period']=='2025')
            if kind=='missing': rows.remove(row)
            elif kind=='invalid': bundle['errors']['15106']='No verificado'
            elif kind=='source': row['source']='another-source'
            elif kind=='geometry': row['geometryVersion']='another-boundary'
            else: rows.append(deepcopy(row))
            with self.subTest(kind=kind):
                result = state_record(bundle, self.codes, '2025')
                self.assertIsNone(result['forestHa'])
                self.assertEqual(result['status'], 'cartografia_parcial')

    def test_missing_baseline_or_changed_source_blocks_state_change(self):
        for change in ('missing', 'fingerprint'):
            bundle = deepcopy(self.bundle)
            rows = bundle['municipalities']['15106']['records']
            before = next(r for r in rows if r['period']=='2024')
            if change=='missing': rows.remove(before)
            else: before['sourceFingerprint']='different-edition'
            with tempfile.TemporaryDirectory() as temp:
                service=ForestService(database=Path(temp)/'history.sqlite3',reference_data=bundle,credentials_ready=False)
                try:
                    row=service.history({'municipality':'15','frequency':'anual','from':'2025','to':'2025'})['rows'][0]
                    self.assertIsNotNone(row['forestHa'])
                    self.assertEqual(row['change'], {'ha':None,'pct':None})
                finally: service.close()

    def test_no_reference_and_future_year_do_not_turn_into_zero(self):
        for bundle, period in ((None,'2025'), (self.bundle,'2026')):
            row=state_record(bundle,self.codes,period)
            self.assertIsNone(row['forestHa'])
            self.assertEqual(row['includedMunicipalities'],0)


if __name__ == '__main__':
    unittest.main()
