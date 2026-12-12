import csv
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from brazil_senate_2026 import DATA, ROUTE, build_brazil_senate, validate
from countries import COUNTRY_VIEW_ASSETS, country_views


class BrazilSenateTest(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(DATA.read_text(encoding='utf-8'))

    def test_controls(self):
        areas = validate(self.raw)['areas']
        self.assertEqual(len(areas), 27)
        self.assertNotIn('ZZ', {a['area'] for a in areas})
        self.assertEqual(sum(a['seats_elected'] for a in areas), 54)
        self.assertEqual(sum(a['participated'] for a in areas), 124_768_485)
        self.assertEqual(sum(a['valid'] for a in areas), 206_651_772)
        rows = [c for a in areas for c in a['candidates']]
        self.assertEqual(Counter(c['status'] for c in rows),
                         {'valid': 276, 'annulled': 11, 'annulled_under_review': 13})
        self.assertEqual(Counter(c['party'] for c in rows if c['elected']),
                         {'PL': 19, 'MDB': 7, 'PT': 6, 'PSB': 3, 'PP': 3, 'NOVO': 3, 'UNIÃO': 3,
                          'PODE': 2, 'PSD': 2, 'PSDB': 2, 'REPUBLICANOS': 2, 'REDE': 1, 'PDT': 1})
        rn = next(a for a in areas if a['area'] == 'RN')
        self.assertEqual(rn['candidates'][1]['candidate'], 'SAMANDA DE LULA')
        self.assertEqual(rn['candidates'][1]['votes'] - rn['candidates'][2]['votes'], 5765)

    def test_rejects_inconsistent_tally_and_winners(self):
        a = self.raw['areas'][0]
        a['candidates'][0]['elected'] = False
        with self.assertRaisesRegex(ValueError, 'AC'):
            validate(self.raw)
        a['candidates'][0]['elected'] = True
        a['selections'] += 1
        with self.assertRaisesRegex(ValueError, 'AC'):
            validate(self.raw)

    def test_page_and_exports(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            nav = country_views('BRA', 'Brazil', 'senate-2026', map_view=None)
            build_brazil_senate(target, lambda t, d, r, b, a: a + b, nav, COUNTRY_VIEW_ASSETS)
            root = target / ROUTE.lstrip('/')
            html = root.with_suffix('.html').read_text(encoding='utf-8')
            self.assertRegex(html, 'data-country-view="senate-2026"[^>]+aria-current="page"')
            data = json.loads(root.with_suffix('.json').read_text(encoding='utf-8'))
            with root.with_suffix('.csv').open(newline='', encoding='utf-8') as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 300)
            self.assertEqual({(r['area'], r['candidate_id']): (int(r['votes']), r['status'], r['elected'] == 'True') for r in rows},
                             {(a['area'], c['candidate_id']): (c['votes'], c['status'], c['elected'])
                              for a in data['areas'] for c in a['candidates']})
            for a in data['areas']:
                self.assertRegex(html, fr'<details><summary>[^<]+</summary><p id="state-{a["area"]}">')
                self.assertIn(f'href="#state-{a["area"]}"', html)
                self.assertIn(a['source'], html)
