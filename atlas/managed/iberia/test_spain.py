"""Certified constituency seats reconcile and stay visible across journeys."""
import csv
import json
from pathlib import Path
import unittest

from iberia.spain import load_data

PUBLIC = Path(__file__).resolve().parents[1] / 'public'


class SpainConstituenciesTest(unittest.TestCase):
    def test_certified_allocation(self):
        data = load_data()
        self.assertEqual(len(data['constituencies']), 52)
        self.assertEqual(sum(a['seat_total'] for a in data['constituencies']), 350)
        madrid = next(a for a in data['constituencies'] if a['name'] == 'Madrid')
        self.assertEqual(madrid['seat_total'], 37)
        self.assertEqual(dict(madrid['seats'])['PP'], 16)
        self.assertIn('boe.es', data['source'])

    def test_downloads_and_navigation(self):
        data = json.loads((PUBLIC / 'iberia/esp/constituencies.json').read_text())
        with (PUBLIC / 'iberia/esp/constituencies.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(sum(int(row['seats']) for row in rows), 350)
        self.assertEqual(len({row['constituency'] for row in rows}), 52)
        self.assertTrue(all(row['election_date'] == data['date'] for row in rows))
        page = (PUBLIC / 'iberia/esp/constituencies.html').read_text()
        self.assertIn('not results of the later 2026 election', page)
        self.assertIn('not all competing lists or vote shares', page)
        self.assertIn('/iberia/esp/constituencies', (PUBLIC / 'iberia/esp.html').read_text())
        coverage = json.loads((PUBLIC / 'coverage.json').read_text())
        spain = next(r for r in coverage['iberian_peers'] if r['code'] == 'ESP')
        self.assertEqual(spain['local_results'], '/iberia/esp/constituencies')
        compare = (PUBLIC / 'compare-countries.html').read_text()
        self.assertIn('2023 constituency seats', compare)
