import csv
import json
from pathlib import Path
import unittest

PUBLIC = Path(__file__).with_name('public')


class PeruGovernorsTest(unittest.TestCase):
    def test_roster_and_provenance(self):
        public = PUBLIC / 'countries/per/governors'
        data = json.loads(public.with_suffix('.json').read_text())
        codes = [row[0] for row in data['constituencies']]
        self.assertEqual(len(codes), 25)
        self.assertEqual(len(set(codes)), 25)
        roster = {code: parties for code, _, parties in data['constituencies']}
        self.assertEqual({k for k, v in roster.items() if v}, {
            'ama', 'anc', 'are', 'caj', 'jun', 'lal', 'lam', 'lim', 'lor',
            'moq', 'pas', 'piu', 'pun', 'tac', 'tum',
        })
        self.assertTrue(all(len(v) == 2 and len(set(v)) == 2 for v in roster.values() if v))
        self.assertEqual(roster['cal'], [])
        old = set(data['historical_2022']['runoff_codes'])
        self.assertEqual(len(old), 9)
        self.assertEqual(len(old.intersection(k for k, v in roster.items() if v)), 7)
        with public.with_suffix('.csv').open(newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 25)
        self.assertEqual(sum(r['runoff_2026'] == 'True' for r in rows), 15)
        self.assertEqual(sum(r['runoff_2022'] == 'True' for r in rows), 9)
        self.assertTrue(all(r['source_2026'] == data['roster_source'] for r in rows))
        html = public.with_suffix('.html').read_text()
        self.assertIn('not a results table', html)
        self.assertIn('not metropolitan Lima', html)
        self.assertIn('aria-current="page"', html)
        self.assertIn('class="ct-table-wrap ct-table"', html)
        self.assertIn('/countries/profile-v2.css', html)
        self.assertIn('/countries/per/governors.csv', html)
        self.assertIn('/countries/per/governors', (PUBLIC / 'countries/per.html').read_text())
        self.assertIn('/countries/per/governors', (PUBLIC / 'upcoming.html').read_text())

    def test_certified_historical_results_are_separate(self):
        route = PUBLIC / 'countries/per/governors'
        archive = route.with_name('governors-2022')
        data = json.loads(archive.with_suffix('.json').read_text())
        records = {row['code']: row for row in data['results']}
        self.assertEqual(data['election_date'], '2022-12-04')
        self.assertEqual(len(data['results']), 9)
        roster = json.loads(route.with_suffix('.json').read_text())
        self.assertEqual(set(records), set(roster['historical_2022']['runoff_codes']))
        self.assertNotIn('results', roster)
        self.assertEqual(sum(row['first_round_leader_lost'] for row in records.values()), 6)
        self.assertEqual(sum(row['winning_organization'] == 'Partido Democrático Somos Perú'
                             for row in records.values()), 5)
        self.assertEqual(records['lim']['winner'], 'Rosa Gloria Vásquez Cuadrado')
        self.assertEqual(records['caj']['winner_share_pct'], 69.4)
        self.assertEqual(records['moq']['runner_up_share_pct'], 47.8)
        callao = records.pop('cal')
        self.assertIsNone(callao['winner_share_pct'])
        self.assertIsNone(callao['runner_up_share_pct'])
        self.assertIn('68.0%', callao['share_note'])
        self.assertIn('67.9%', callao['share_note'])
        for row in records.values():
            self.assertGreater(row['winner_share_pct'], 50)
            self.assertAlmostEqual(row['winner_share_pct'] + row['runner_up_share_pct'], 100)
        with archive.with_suffix('.csv').open(newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 9)
        self.assertTrue(all(r['certification_source'] == data['certification_source'] for r in rows))
        self.assertTrue(all(r['shares_source'] == data['shares_source'] for r in rows))
        self.assertEqual(next(r['winner_share_pct'] for r in rows if r['constituency_code'] == 'cal'), '')
        html = route.with_suffix('.html').read_text()
        self.assertIn('id="results-2022"', html)
        self.assertIn('aria-label="2022 certified runoff results" tabindex="0"', html)
        self.assertIn('/countries/per/governors-2022.csv', html)
        self.assertIn('/countries/per/governors-2022.json', html)
        self.assertIn(data['certification_source'], html)
        self.assertIn(data['shares_source'], html)


if __name__ == '__main__':
    unittest.main()
