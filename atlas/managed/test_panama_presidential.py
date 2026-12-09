"""Panama 2024 official geography, candidate totals and archive isolation."""
import csv
from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import panama_presidential as p
from comparison.cross_country import comparison_rows
from comparison.regional import structure_comparison

PUBLIC = Path(__file__).parent / 'public'


class PanamaPresidentialTest(unittest.TestCase):
    def test_geography_and_arithmetic(self):
        d = p.load_data(); self.assertEqual(len(d['groups']), 13)
        self.assertEqual(sum(len(g['circuits']) for g in d['groups']), 39)
        self.assertEqual(d['national']['valid'], 2275179)
        self.assertEqual(d['national']['votes'][1], 778763)
        self.assertEqual(d['groups'][-1]['valid'], 4104)
        circuit = d['groups'][10]['circuits'][1]
        self.assertEqual((circuit['name'], circuit['votes'][2], circuit['votes'][5]), ('Circuito 12.2', 6266, 150))
        bad = deepcopy(d); bad['groups'][0]['circuits'][0]['votes'][0] += 1
        with patch.object(p.json, 'loads', return_value=bad):
            with self.assertRaises(ValueError): p.load_data()

    def test_comparison_and_exports(self):
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())
        self.assertEqual(next(x for x in votes['PAN']['pres'] if x['date']=='2024-05-05')['src'], 'PPEG')
        country = next(x for x in comparison_rows(votes) if x['code']=='PAN')
        self.assertEqual(country['ballot']['source']['label'], 'Panama electoral tribunal')
        self.assertEqual(country['ballot']['candidate_vote_denominator'], 2275179)
        self.assertEqual(structure_comparison('PAN', votes['PAN'])['ballots']['first'][-1]['date'], '2024-05-05')
        with (PUBLIC / 'countries/pan/presidential-2024.csv').open(encoding='utf-8', newline='') as f: rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 53 * 8)
        self.assertEqual(sum(int(r['votes']) for r in rows if r['scope']=='national'), 2275179)
        self.assertEqual(sum(int(r['votes']) for r in rows if r['scope']=='advance'), 4104)
        page = (PUBLIC / 'countries/pan/presidential-2024.html').read_text()
        for text in ('39 circuits', 'Naso Tjër Di', 'Emberá Wounaan', '50.7%', '0.38%'): self.assertIn(text, page)
        ledger = json.loads((PUBLIC / 'coverage.json').read_text())
        pan = next(r for r in ledger['latin_america'] if r['code']=='PAN')
        self.assertIn('/countries/pan/presidential-2024', [r['url'] for r in pan['local_results']])

if __name__ == '__main__': unittest.main()
