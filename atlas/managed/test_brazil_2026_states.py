import csv
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from brazil_2026_states import DATA, ROUTE, build_brazil_2026_states, load_data
from countries import COUNTRY_VIEW_ASSETS, country_views


class BrazilStateResultsTest(unittest.TestCase):
    def test_roster_and_independent_controls(self):
        first, runoff = load_data()['rounds']
        for item, expected in ((first, 119300788), (runoff, 124082273)):
            self.assertEqual(Counter(a['kind'] for a in item['areas']),
                             {'state': 26, 'federal_district': 1, 'overseas': 1})
            self.assertEqual(sum(a['valid_votes'] for a in item['areas']), expected)
        df = next(a for a in runoff['areas'] if a['area'] == 'DF')
        self.assertEqual(df['valid_votes'], 1804766)
        self.assertEqual(df['candidates'][0]['votes'], 979542)

    def test_corrupt_returns_fail_closed(self):
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / 'bad.json'
            payload = json.loads(DATA.read_text())
            area = payload[0]['areas'][0]
            a, b = list(area['votes'])[:2]
            area['votes'][a] += 1
            area['votes'][b] -= 1
            p.write_text(json.dumps(payload))
            with self.assertRaisesRegex(ValueError, 'national round 1'):
                load_data(p)
            payload[0]['areas'][0] = payload[0]['areas'][1]
            p.write_text(json.dumps(payload))
            with self.assertRaisesRegex(ValueError, 'area roster'):
                load_data(p)

    def test_page_links_and_exports(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            nav = country_views('BRA', 'Brazil', 'presidential-2026-states', map_view=None)
            build_brazil_2026_states(target, lambda t, d, r, b, a: a + b, nav, COUNTRY_VIEW_ASSETS)
            root = target / ROUTE.lstrip('/')
            html = root.with_suffix('.html').read_text()
            self.assertRegex(html, 'data-country-view="presidential-2026-states"[^>]+aria-current="page"')
            self.assertLess(html.index('id="runoff"'), html.index('id="first-round-ac"'))
            data = json.loads(root.with_suffix('.json').read_text())
            with root.with_suffix('.csv').open(newline='') as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 392)
            expected = {}
            for item, label in zip(data['rounds'], ('first-round', 'runoff'), strict=True):
                for a in item['areas']:
                    anchor = f'{label}-{a["area"].lower()}'
                    self.assertEqual(html.count(f'id="{anchor}"'), 1)
                    self.assertIn(f'href="#{anchor}"', html)
                    for c in a['candidates']:
                        expected[str(item['round']), a['area'], c['candidate_id']] = c['votes']
            self.assertEqual({(r['round'], r['area'], r['candidate_id']): int(r['votes']) for r in rows}, expected)
