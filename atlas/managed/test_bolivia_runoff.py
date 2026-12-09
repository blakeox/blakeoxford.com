"""Official Bolivia first-round and geographic runoff returns."""
import csv
import json
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch
import bolivia_runoff as b
from comparison.regional import bolivia_2025_ballots

PUBLIC = Path(__file__).parent / 'public'

class BoliviaRunoffTest(unittest.TestCase):
    def test_reconciliation(self):
        data = b.load_bolivia()
        self.assertEqual(len(data['departments']), 9)
        self.assertEqual(len(data['overseas']), 22)
        self.assertEqual(sum(len(x['cities']) for x in data['overseas']), 66)
        self.assertEqual(b.sum_rows(data['departments']), b.DOMESTIC)
        self.assertEqual(b.sum_rows(data['overseas']), b.OVERSEAS)
        first, runoff = bolivia_2025_ballots()
        self.assertEqual(first['candidate_vote_denominator'], 5356534)
        self.assertEqual(runoff['candidate_vote_denominator'], 6404195)
        bad = deepcopy(data); bad['overseas'][1]['cities'][0]['votes'][0] += 1
        with patch.object(b.json, 'loads', return_value=bad):
            with self.assertRaises(ValueError): b.load_bolivia()

    def test_exports_and_navigation(self):
        root = PUBLIC / 'countries/bol'
        with (root / 'runoff-2025.csv').open(encoding='utf-8', newline='') as f: rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 100)
        national = next(r for r in rows if r['scope'] == 'national')
        self.assertEqual((national['pdc_votes'], national['libre_votes']), ('3519534', '2884661'))
        argentina = next(r for r in rows if r['scope'] == 'overseas_country' and r['area'] == 'Argentina')
        self.assertEqual((argentina['pdc_votes'], argentina['libre_votes']), ('42868', '9760'))
        page = (root / 'runoff-2025.html').read_text()
        for text in ('3,519,534', '2,884,661', 'Buenos Aires', 'Municipal results are not yet indexed', '2019 election was annulled'):
            self.assertIn(text, page)
        ledger = json.loads((PUBLIC / 'coverage.json').read_text())
        country = next(x for x in ledger['latin_america'] if x['code'] == 'BOL')
        self.assertIn('/countries/bol/runoff-2025', [x['url'] for x in country['local_results']])
        compare = (PUBLIC / 'compare-countries.html').read_text()
        self.assertIn('2025 presidential runoff departments and overseas', compare)
        self.assertIn('5,356,534', compare)

if __name__ == '__main__': unittest.main()
