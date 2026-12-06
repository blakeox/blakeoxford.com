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
        self.assertEqual(callao['winner_share_pct'], 67.951)
        self.assertEqual(callao['runner_up_share_pct'], 32.049)
        self.assertIn('certified', callao['share_note'])
        for row in records.values():
            self.assertGreater(row['winner_share_pct'], 50)
            self.assertAlmostEqual(row['winner_share_pct'] + row['runner_up_share_pct'], 100)
        with archive.with_suffix('.csv').open(newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 9)
        self.assertTrue(all(r['certification_source'] == data['certification_source'] for r in rows))
        non_callao = [r for r in rows if r['constituency_code'] != 'cal']
        self.assertTrue(all(r['shares_source'] == data['shares_source'] for r in non_callao))
        callao_csv = next(r for r in rows if r['constituency_code'] == 'cal')
        self.assertEqual(callao_csv['winner_share_pct'], '67.951')
        self.assertEqual(callao_csv['shares_source'], callao['shares_source'])
        self.assertIn('certified', callao_csv['share_precision'])
        html = route.with_suffix('.html').read_text()
        self.assertIn('id="results-2022"', html)
        self.assertIn('aria-label="2022 certified runoff results" tabindex="0"', html)
        self.assertIn('/countries/per/governors-2022.csv', html)
        self.assertIn('/countries/per/governors-2022.json', html)
        self.assertIn(data['certification_source'], html)
        self.assertIn(data['shares_source'], html)


    def test_callao_certified_districts_reconcile(self):
        archive = PUBLIC / 'countries/per/governors-2022-callao'
        data = json.loads(archive.with_suffix('.json').read_text())
        districts, region = data['districts'], data['regional']
        self.assertEqual(data['district_code_system'], 'INEI UBIGEO')
        self.assertEqual({row['code'] for row in districts}, {f'07010{i}' for i in range(1, 8)})
        self.assertEqual(len(districts), 7)
        self.assertEqual([region[k] for k in ('mas_callao', 'contigo_callao', 'null', 'blank', 'valid', 'cast')],
                         [370783, 174879, 40645, 4216, 545662, 590523])
        for k in ('mas_callao', 'contigo_callao', 'null', 'blank', 'valid', 'cast'):
            self.assertEqual(sum(row[k] for row in districts), region[k])
        self.assertEqual([r['name'] for r in districts if r['contigo_callao'] > r['mas_callao']], ['La Punta'])
        for r in [*districts, region]:
            self.assertEqual(r['valid'], r['mas_callao'] + r['contigo_callao'])
            self.assertEqual(r['cast'], r['valid'] + r['blank'] + r['null'])
            self.assertAlmostEqual(r['contigo_callao_share_pct'], 100 * r['contigo_callao'] / r['valid'], places=3)
        with archive.with_suffix('.csv').open(newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r['code'] for r in rows], [r['code'] for r in districts])
        self.assertTrue(all(r['proclamation_mirror'] == data['proclamation_mirror'] for r in rows))
        html = (PUBLIC / 'countries/per/governors.html').read_text()
        self.assertIn('href="#callao-2022"', html)
        self.assertIn('id="callao-2022"', html)
        self.assertIn('60.86%', html)
        self.assertIn('aria-label="Callao district vote totals" tabindex="0"', html)
        self.assertIn('/countries/per/governors-2022-callao.csv', html)
        self.assertIn('/countries/per/governors-2022-callao.json', html)


if __name__ == '__main__':
    unittest.main()
