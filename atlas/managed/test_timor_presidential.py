"""Certified national results and published runoff areas stay reconciled."""
import csv
import json
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch
import timor_presidential as t

PUBLIC = Path(__file__).parent / 'public'

class TimorPresidentialTest(unittest.TestCase):
    def test_national_and_area_totals(self):
        d = t.load_tl_presidential()
        self.assertEqual([sum(a['votes'][i] for a in d['areas']) for i in range(2)], [398028, 242939])
        self.assertEqual([sum(a['votes'][i] for a in d['areas'][13:]) for i in range(2)], [943, 966])
        self.assertEqual([d[s]['abandoned'] for s in ('first', 'runoff')], [53, 17])
        bad = deepcopy(d); bad['areas'][7]['votes'][0] += 1
        with patch.object(t.json, 'loads', return_value=bad):
            with self.assertRaises(ValueError): t.load_tl_presidential()

    def test_exports_and_journey(self):
        root = PUBLIC / 'world/tls'
        with (root / 'presidential.csv').open(encoding='utf-8', newline='') as f: rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 54)
        lautem = [r for r in rows if r['area'] == 'Lautém']
        self.assertEqual([int(r['votes']) for r in lautem], [17106, 17035])
        page = (root / 'presidential.html').read_text()
        for text in ('303,477', '398,028', '17,106', '53 short', '17 short', 'abandoned ballots', 'First-round local candidate counts are not indexed'):
            self.assertIn(text, page)
        ledger = json.loads((PUBLIC / 'coverage.json').read_text())
        country = next(x for x in ledger['other_cplp_members'] if x['code'] == 'TLS')
        self.assertIn('/world/tls/presidential', [x['url'] for x in country['additional_local_results']])
        self.assertIn('/world/tls/presidential', (PUBLIC / 'world/tls.html').read_text())
        compare = (PUBLIC / 'compare-countries.html').read_text()
        self.assertIn('651,859', compare)
        self.assertIn('José Ramos Horta', compare)
        self.assertIn('2022 presidential runoff areas', compare)

if __name__ == '__main__': unittest.main()
