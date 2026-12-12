import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from brazil_2026 import ROUTE, build_brazil_2026, load_data
from comparison.regional import ballot_html, brazil_2026_ballots, brazil_2022_ballot
from countries import COUNTRY_VIEW_ASSETS, country_views, reconciled_profile_country
from history.timelines import rows


class Brazil2026Test(unittest.TestCase):
    def test_exports_and_national_rollups(self):
        data = load_data()
        self.assertEqual([r['valid_votes'] for r in data['rounds']], [119300788, 124082273])
        with TemporaryDirectory() as tmp:
            nav = country_views("BRA", "Brazil", "presidential-2026", map_view=None)
            build_brazil_2026(Path(tmp), lambda title, description, route, body, css: css + body, nav, COUNTRY_VIEW_ASSETS)
            path = Path(tmp) / ROUTE.lstrip('/')
            self.assertEqual(json.loads(path.with_suffix('.json').read_text()), data)
            with path.with_suffix('.csv').open(newline='') as f:
                exported = list(csv.DictReader(f))
            self.assertEqual(len(exported), 14)
            for item in data['rounds']:
                picked = [r for r in exported if int(r['round']) == item['round']]
                self.assertEqual(sum(int(r['votes']) for r in picked), item['valid_votes'])
            html = path.with_suffix('.html').read_text()
            self.assertIn('4,430,191', html)
            self.assertIn('id="runoff"', html)
            self.assertIn('href="/countries/views-v1.css"', html)
            self.assertIn('data-country-view="presidential-2026"', html)
            self.assertRegex(html, r'data-country-view="presidential-2026"[^>]+aria-current="page"')
            self.assertIn('href="/timelines/bra"', html)
            self.assertIn('do not provide state, municipal, or congressional results', html)

    def test_views_distinguish_national_from_archive(self):
        first, runoff = brazil_2026_ballots()
        self.assertEqual(first['detail_href'], ROUTE + '#first-round')
        self.assertEqual(runoff['detail_href'], ROUTE + '#runoff')
        self.assertIn('View national first-round results', ballot_html(first))
        self.assertIn('View national runoff results', ballot_html(runoff))
        self.assertNotIn('areas</a>', ballot_html(first) + ballot_html(runoff))
        self.assertEqual(len(brazil_2022_ballot()['candidates']), 11)
        country = {'pres': [], 'leg': []}
        profile = reconciled_profile_country('BRA', country)
        self.assertFalse(country['pres'])
        self.assertTrue(profile['pres'][0]['profile_no_archive_map'])
        self.assertEqual(len(profile['pres'][0]['run']), 2)
        presidential = [event for event in rows('BRA', country) if event['type'] in ('presidential', 'runoff')]
        self.assertEqual({e['date'] for e in presidential}, {'2026-10-04', '2026-10-25'})
        self.assertTrue(all(e['href'].startswith(ROUTE + '#') for e in presidential))
