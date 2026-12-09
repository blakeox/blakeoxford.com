"""Haiti preliminary geography remains distinct from final national results."""
import csv
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import haiti_departments as h

PUBLIC = Path(__file__).parent / 'public'


class HaitiDepartmentsTest(unittest.TestCase):
    def test_source_totals_and_no_candidate(self):
        data = h.load_data()
        self.assertEqual(len(data['departments']), 10)
        self.assertEqual(len(data['candidates']), 28)
        no = next(c for c in data['candidates'] if c.get('no_candidate'))
        self.assertEqual(no['total'], 7234)
        self.assertEqual(data['candidates'][0]['votes'][3], 25874)
        self.assertEqual(data['candidates'][2]['votes'][4], 28498)
        bad = deepcopy(data); bad['candidates'][0]['votes'][0] += 1
        with patch.object(h.json, 'loads', return_value=bad):
            with self.assertRaises(ValueError): h.load_data()

    def test_published_csv_and_scope(self):
        root = PUBLIC / 'countries/hti'
        with (root / 'departments.csv').open(encoding='utf-8', newline='') as f: rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 280)
        self.assertEqual(sum(int(r['votes']) for r in rows), 1069646)
        self.assertEqual(sum(int(r['votes']) for r in rows if r['choice'].startswith('No candidate')), 7234)
        page = (root / 'departments.html').read_text()
        for text in ('Preliminary, not final', '27 candidates', '1,062,839', '7,203', '7,234'):
            self.assertIn(text, page)
        ledger = json.loads((PUBLIC / 'coverage.json').read_text())
        haiti = next(x for x in ledger['latin_america'] if x['code'] == 'HTI')
        self.assertIn('/countries/hti/departments', [x['url'] for x in haiti['local_results']])
        self.assertIn('/countries/hti/departments', (PUBLIC / 'compare-countries.html').read_text())

if __name__ == '__main__': unittest.main()
