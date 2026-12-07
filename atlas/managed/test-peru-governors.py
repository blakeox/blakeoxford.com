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
        journal_rows = [r for r in rows if r['constituency_code'] not in ('cal', 'cus')]
        self.assertTrue(all(r['shares_source'] == data['shares_source'] for r in journal_rows))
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


    def test_cusco_certified_provinces_reconcile(self):
        archive = PUBLIC / 'countries/per/governors-2022-cusco'
        data = json.loads(archive.with_suffix('.json').read_text())
        provinces, region = data['provinces'], data['regional']
        self.assertEqual(data['province_code_system'], 'INEI UBIGEO')
        self.assertEqual({p['code'] for p in provinces}, {f'08{i:02d}00' for i in range(1, 14)})
        self.assertEqual(len(provinces), 13)
        self.assertEqual([region[k] for k in ('somos_peru', 'inka_pachakuteq', 'null', 'blank', 'valid', 'cast')],
                         [351792, 259262, 95877, 10426, 611054, 717357])
        for key in ('somos_peru', 'inka_pachakuteq', 'null', 'blank', 'valid', 'cast'):
            self.assertEqual(sum(p[key] for p in provinces), region[key])
        self.assertEqual([p['name'] for p in provinces if p['inka_pachakuteq'] > p['somos_peru']],
                         ['Cusco', 'La Convención'])
        for p in [*provinces, region]:
            self.assertEqual(p['valid'], p['somos_peru'] + p['inka_pachakuteq'])
            self.assertEqual(p['cast'], p['valid'] + p['blank'] + p['null'])
            self.assertAlmostEqual(p['somos_peru_share_pct'], 100 * p['somos_peru'] / p['valid'], places=3)
        with archive.with_suffix('.csv').open(newline='', encoding='utf-8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([r['code'] for r in rows], [p['code'] for p in provinces])
        self.assertTrue(all(r['proclamation_mirror'] == data['proclamation_mirror'] for r in rows))
        historical = json.loads((PUBLIC / 'countries/per/governors-2022.json').read_text())
        result = next(row for row in historical['results'] if row['code'] == 'cus')
        self.assertEqual(result['winner_share_pct'], 57.571)
        self.assertEqual(result['runner_up_share_pct'], 42.429)
        self.assertEqual(result['shares_source'], data['proclamation_mirror'])
        html = (PUBLIC / 'countries/per/governors.html').read_text()
        self.assertIn('href="#cusco-2022"', html)
        self.assertIn('id="cusco-2022"', html)
        self.assertIn('aria-label="Cusco province vote totals" tabindex="0"', html)
        self.assertIn('/countries/per/governors-2022-cusco.csv', html)
        self.assertIn('/countries/per/governors-2022-cusco.json', html)


    def test_turnout_and_registration_remain_distinct(self):
        public = PUBLIC / 'countries/per/governors'
        archive = public.with_name('governors-turnout')
        data = json.loads(archive.with_suffix('.json').read_text())
        all_runs, matched = data['all_runoffs'], data['matched_runoffs']
        self.assertEqual(list(all_runs.values()), [9, 6892945, 4576894, 66.4, 15, 12474107])
        self.assertEqual(list(matched.values()), [7, 5010049, 3269014, 65.25, 7, 5394763])
        self.assertEqual(data['matched_constituency_codes'], ['ama', 'caj', 'lam', 'lim', 'moq', 'pas', 'piu'])
        rows = {r['constituency_code']: r for r in data['constituencies']}
        self.assertEqual(len(rows), 17)
        for code, rounded in {'ama': 56.6, 'caj': 57.7, 'cal': 71.1, 'moq': 74.5, 'pas': 59.9}.items():
            self.assertLess(abs(rows[code]['turnout_pct_2022'] - rounded), 0.10)
        for code, region in [('cal', 'callao'), ('cus', 'cusco')]:
            certified = json.loads(public.with_name(f'governors-2022-{region}').with_suffix('.json').read_text())
            self.assertEqual(rows[code]['ballots_cast_2022'], certified['regional']['cast'])
            self.assertIsNone(rows[code]['registered_2026'])
        self.assertIsNone(rows['lal']['turnout_pct_2022'])
        self.assertEqual(rows['lal']['registered_2026'], 1565919)
        self.assertFalse(any('turnout_pct_2026' in row or 'ballots_cast_2026' in row for row in rows.values()))
        with archive.with_suffix('.csv').open(newline='', encoding='utf-8') as f:
            exported = list(csv.DictReader(f))
        self.assertEqual(len(exported), 17)
        for row in exported:
            self.assertEqual(row, {k: '' if v is None else str(v)
                                   for k, v in rows[row['constituency_code']].items()})
        html = public.with_suffix('.html').read_text()
        self.assertIn('href="#runoff-turnout"', html)
        self.assertIn('id="runoff-turnout"', html)
        self.assertIn('aria-label="Peru runoff turnout and registration" tabindex="0"', html)
        self.assertIn('12,474,107', html)
        self.assertIn('not the number who voted', html)
        self.assertIn('/countries/per/governors-turnout.csv', html)
        self.assertIn('/countries/per/governors-turnout.json', html)


    def test_2010_regional_runoffs_result_register_trend_and_downloads(self):
        archive = PUBLIC / 'countries/per/governors-2010'
        data = json.loads(archive.with_suffix('.json').read_text(encoding='utf-8'))
        self.assertEqual((data['election_date'], data['office']), ('2010-12-05', 'Regional president'))
        results = {r['code']: r for r in data['results']}
        self.assertEqual(set(results), {'ama', 'aya', 'huc', 'ica', 'lam', 'lim', 'mdd', 'pas', 'pun', 'tum'})
        totals = data['totals']
        self.assertEqual(totals, dict(valid=2864976, blank=33448, null_votes=228329, cast=3126753,
                                     registered=4058821, male_registered=2037216,
                                     female_registered=2021605, turnout_pct=77.04))
        self.assertEqual({r['code'] for r in results.values() if r['first_round_lead_reversed']},
                         {'aya', 'lim', 'pas', 'pun', 'tum'})
        self.assertEqual(results['lim']['cast'], 483688)
        self.assertEqual(results['pas']['cast'], 116947)
        matched = data['matched_history']
        self.assertEqual(matched['codes'], ['lim', 'pas'])
        self.assertEqual(list(matched['by_year']), ['2010', '2014', '2018', '2022'])
        self.assertEqual([v['turnout_pct'] for v in matched['by_year'].values()], [77.65, 75.53, 75.62, 68.14])
        with archive.with_suffix('.csv').open(newline='', encoding='utf-8') as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 10)
        for row in rows:
            exact = results[row['code']]
            self.assertEqual(int(row['winner_votes']) + int(row['runner_up_votes']), exact['valid'])
            self.assertEqual(int(row['male_registered']) + int(row['female_registered']), exact['registered'])
            self.assertEqual(row['results_source'], exact['results_source'])
        html = (PUBLIC / 'countries/per/governors.html').read_text(encoding='utf-8')
        self.assertIn('href="#results-2010"', html)
        self.assertIn('aria-label="2010 regional runoff results" tabindex="0"', html)
        self.assertIn('69,244 more ballots', html)
        self.assertIn('Male and Female describe registration, not voters or votes.', html)

    def test_2014_certified_runoff_manifest_and_matched_turnout(self):
        archive = PUBLIC / 'countries/per/governors-2014'
        data = json.loads(archive.with_suffix('.json').read_text())
        self.assertEqual(data['election_date'], '2014-12-07')
        self.assertEqual(data['office'], 'Regional president')
        results = {r['code']: r for r in data['results']}
        self.assertEqual(set(results), {'anc', 'apu', 'are', 'cus', 'huc', 'ica', 'jun',
                                        'lim', 'mdd', 'pas', 'pun', 'sam', 'tac', 'tum'})
        self.assertEqual({r['code'] for r in results.values() if r['credentials_reserved_at_certification']}, {'anc'})
        self.assertEqual({r['code'] for r in results.values() if r['winner_organization_type'] == 'National party'},
                         {'ica', 'mdd', 'pas', 'sam'})
        self.assertEqual((results['pas']['margin_pp'], results['are']['margin_pp']), (0.92, 1.13))
        self.assertEqual(data['totals']['turnout_pct'], 75.88)
        matched = data['matched_history']
        self.assertEqual(matched['codes'], ['lim', 'pas'])
        self.assertEqual([v['turnout_pct'] for v in matched['by_year'].values()], [75.53, 75.62, 68.14])
        with archive.with_suffix('.csv').open(newline='', encoding='utf-8') as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 14)
        for row in rows:
            exact = results[row['code']]
            self.assertEqual(int(row['winner_votes']), exact['winner_votes'])
            self.assertEqual(int(row['cast']), exact['cast'])
            self.assertEqual(row['certification_source'], data['sources']['certification'])
        html = (PUBLIC / 'countries/per/governors.html').read_text()
        self.assertIn('href="#results-2014"', html)
        self.assertIn('aria-label="2014 certified runoff results" tabindex="0"', html)

    def test_2018_runoff_turnout_and_first_round_context(self):
        archive = PUBLIC / 'countries/per/governors-2018'
        data = json.loads(archive.with_suffix('.json').read_text())
        self.assertEqual(data['election_date'], '2018-12-09')
        self.assertEqual(data['first_round_date'], '2018-10-07')
        self.assertEqual(data['all_runoffs'], dict(registered=9054894, ballots_cast=6453719, turnout_pct=71.27))
        rows = {r['constituency_code']: r for r in data['results']}
        self.assertEqual(set(rows), {'ama', 'anc', 'apu', 'are', 'aya', 'caj', 'cus', 'huc',
                                    'lim', 'mdd', 'pas', 'piu', 'sam', 'tac', 'tum'})
        self.assertEqual({c for c, r in rows.items() if r['first_round_leader_lost']},
                         {'ama', 'anc', 'caj', 'huc', 'lim', 'piu', 'sam'})
        self.assertEqual(rows['lim']['winner']['name'], 'Ricardo Chavarría Oria')
        self.assertEqual(rows['lim']['winner']['first_round_valid_share_pct'], 15.23)
        self.assertEqual(rows['pas']['ballots_cast'], 129055)
        self.assertEqual(data['matched_2022']['codes'], ['ama', 'caj', 'cus', 'lim', 'pas', 'piu'])
        self.assertEqual(data['matched_2022']['turnout_pct_2018'], 70.65)
        self.assertEqual(data['matched_2022']['turnout_pct_2022'], 64.83)
        with archive.with_suffix('.csv').open(encoding='utf-8', newline='') as f:
            exported = {r['constituency_code']: r for r in csv.DictReader(f)}
        self.assertEqual(set(exported), set(rows))
        self.assertEqual(exported['lim']['winner_october_first_round_valid_share_pct'], '15.23')
        self.assertNotIn('winner_share_pct', exported['lim'])
        self.assertEqual(exported['lim']['certification_source'], data['sources']['certification'])
        html = archive.with_name('governors').with_suffix('.html').read_text()
        self.assertIn('href="#results-2018"', html)
        self.assertIn('aria-label="2018 certified runoff winners" tabindex="0"', html)
        self.assertIn('October first-round shares', html)


if __name__ == '__main__':
    unittest.main()
