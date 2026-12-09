"""Certified Chile first rounds retain national totals, geography and source scope."""
import csv
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import chile_first_rounds as chile
from comparison.regional import chile_ballots, structure_comparison

PUBLIC = Path(__file__).parent / 'public'


class ChileFirstRoundsTest(unittest.TestCase):
    def test_primary_source_figures_and_reconciliation(self):
        old, new = chile.load_data()['cycles']
        self.assertEqual(old['national'][-3:], [7028345, 7114318, 15030974])
        self.assertEqual(new['national'][-3:], [12975034, 13478426, 15779102])
        self.assertEqual((old['areas'][-1]['values'][0], new['areas'][-1]['values'][1]), (18173, 29763))
        self.assertEqual(new['areas'][0]['values'][0], 64165)
        self.assertEqual(len(old['areas']), 17)
        bad = deepcopy(chile.load_data())
        bad['cycles'][1]['areas'][0]['values'][0] += 1
        with patch.object(chile.json, 'loads', return_value=bad):
            with self.assertRaises(ValueError):
                chile.load_data()

    def test_latest_first_round_and_runoff_are_distinct(self):
        first, runoffs = chile_ballots()
        self.assertEqual((first[-1]['candidates'][0]['candidate'], first[-1]['candidate_vote_denominator']), ('Jeannette Jara Román', 12975034))
        self.assertEqual(runoffs[-1]['candidates'][0]['candidate'], 'José Antonio Kast')
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())
        series = structure_comparison('CHL', votes['CHL'])
        self.assertEqual(series['ballots']['first'][-1]['date'], '2025-11-16')
        self.assertEqual(series['ballots']['runoff'][-1]['date'], '2025-12-14')
        self.assertNotIn('2025-11-16', [r['date'] for r in votes['CHL']['pres']])

    def test_published_exports_and_coverage(self):
        root = PUBLIC / 'countries/chl'
        with (root / 'first-rounds.csv').open(encoding='utf-8', newline='') as file:
            rows = list(csv.DictReader(file))
        self.assertEqual(len(rows), 18 * (7+8))
        for cycle in chile.load_data()['cycles']:
            selected = [r for r in rows if r['date'] == cycle['date'] and r['area_id'] == '0']
            self.assertEqual(sum(int(r['candidate_votes']) for r in selected), cycle['national'][-3])
        page = (root / 'first-rounds.html').read_text()
        self.assertIn('Jeannette Jara led the 2025 first round', page)
        self.assertIn('7,082,345', page)
        self.assertIn('7,028,345', page)
        coverage = json.loads((PUBLIC / 'coverage.json').read_text())
        row = next(r for r in coverage['latin_america'] if r['code'] == 'CHL')
        self.assertIn('/countries/chl/first-rounds', [r['url'] for r in row['local_results']])


if __name__ == '__main__':
    unittest.main()
