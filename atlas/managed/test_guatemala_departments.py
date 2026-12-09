"""Preliminary Guatemala local returns must not become certified national totals."""
import csv
import json
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch
import guatemala_departments as g

PUBLIC = Path(__file__).parent / 'public'

class GuatemalaDepartmentsTest(unittest.TestCase):
    def test_scope_and_validation(self):
        data = g.load_data()
        self.assertEqual(len(data), 23)
        central = next(x for x in data if x['name'] == 'Central District')
        self.assertEqual(central['first']['SEMILLA'], 138592)
        self.assertEqual(central['runoff']['SEMILLA'], 377500)
        bad = deepcopy(data); bad[0]['first']['UNE'] += 1
        with patch.object(g.json, 'loads', return_value=bad):
            with self.assertRaises(ValueError): g.load_data()

    def test_exports_and_navigation(self):
        root = PUBLIC / 'countries/gtm'
        with (root / 'departments.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 23 * 26)
        self.assertTrue(all(r['status'] == 'preliminary tabulation, not certified' for r in rows))
        page = (root / 'departments.html').read_text()
        for text in ('Preliminary tabulation, not certified', '888,924', '881,592', 'Overseas votes', 'including blank and invalid'):
            self.assertIn(text, page)
        ledger = json.loads((PUBLIC / 'coverage.json').read_text())
        country = next(x for x in ledger['latin_america'] if x['code'] == 'GTM')
        self.assertIn('/countries/gtm/departments', [x['url'] for x in country['local_results']])
        self.assertIn('/countries/gtm/departments', (PUBLIC / 'compare-countries.html').read_text())

if __name__ == '__main__': unittest.main()
