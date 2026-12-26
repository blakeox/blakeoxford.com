"""Unit and output smoke tests for same-stage national election comparisons."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from comparison.regional import ballot, build_regional_comparisons, structure_comparison

ATLAS = Path(__file__).resolve().parents[2]
PROFILES = (json.loads((ATLAS / 'styled/regional-votes.json').read_text())
            | json.loads((ATLAS / 'latam-data/votes-extra.json').read_text()))
MISSING = {'BLZ', 'CUB', 'GUY', 'HTI', 'SUR'}


class RegionalComparisonTest(unittest.TestCase):
    def test_coverage_and_links(self):
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / 'regional-votes.json').write_text(json.dumps(PROFILES, ensure_ascii=False))
            build_regional_comparisons(out, out, lambda title, desc, route, body, css: css + body)
            outputs = out / 'compare'
            self.assertEqual(len(list(outputs.glob('*.json'))), 21)
            self.assertEqual(len(list(outputs.glob('*.html'))), 21)
            for code in set(PROFILES) - {'ARG', 'MEX'}:
                slug = code.lower()
                data = json.loads((outputs / f'{slug}.json').read_text())
                page = (outputs / f'{slug}.html').read_text()
                self.assertIn(f'/countries/{slug}', page)
                self.assertEqual(data['pair_count'], len(data['pairs']))
                if code in MISSING:
                    self.assertEqual(data['status'], 'not_comparable')
                    self.assertEqual(data['pair_count'], 0)
                    self.assertTrue(data['reason'])
                    self.assertIn('No presidential comparison available', page)
                else:
                    self.assertEqual(data['status'], 'available')
                    self.assertGreater(data['pair_count'], 0)
                    self.assertIsNone(data['reason'])
                    self.assertIn('<details class="panel rc-panel" open>', page)
                    self.assertIn('Turnout is not calculated', page)

    def test_source_and_exact_denominator(self):
        guatemala = structure_comparison('GTM', PROFILES['GTM'])
        first = next(row for row in guatemala['ballots']['first'] if row['date'] == '2023-06-25')
        runoff = next(row for row in guatemala['ballots']['runoff'] if row['date'] == '2023-08-20')
        self.assertEqual((len(first['candidates']), first['candidate_vote_denominator']), (22, 4212460))
        self.assertEqual(first['candidates'][0]['votes'], 888924)
        self.assertEqual((runoff['candidate_vote_denominator'], runoff['candidates'][0]['votes']), (4010382, 2442718))
        self.assertNotIn('map_href', first)
        self.assertIn('56,832', guatemala['note'])
        paraguay = structure_comparison('PRY', PROFILES['PRY'])
        final = next(row for row in paraguay['ballots']['first'] if row['date'] == '2023-04-30')
        self.assertEqual(final['candidate_vote_denominator'], 2939087)
        self.assertEqual(len(final['candidates']), 13)
        self.assertEqual(final['candidates'][0]['votes'], 1291209)
        self.assertEqual(final['source']['type'], 'official_proclamation')
        ecuador = structure_comparison('ECU', PROFILES['ECU'])
        first_old, first_new = ecuador['ballots']['first']
        self.assertEqual((first_old['date'], first_new['date']), ('2023-08-20', '2025-02-09'))
        self.assertEqual((first_old['candidate_vote_denominator'], first_new['candidate_vote_denominator']),
                         (9864640, 10251189))
        self.assertEqual((len(first_old['candidates']), len(first_new['candidates'])), (8, 16))
        self.assertEqual(first_new['source']['type'], 'observation_report')
        self.assertIn('4,078', ecuador['note'])
        old, new = ecuador['ballots']['runoff']
        self.assertEqual((old['date'], new['date']), ('2023-10-15', '2025-04-13'))
        self.assertEqual((old['candidate_vote_denominator'], new['candidate_vote_denominator']), (10132226, 10553878))
        self.assertEqual(new['source']['type'], 'official_proclamation')
        self.assertAlmostEqual(ecuador['pairs'][0]['leader_margin_change_pp'], 7.5872, 4)
        peru = structure_comparison('PER', PROFILES['PER'])
        self.assertEqual([r['date'] for r in peru['ballots']['runoff']][-3:], ['2016-06-05', '2021-06-06', '2026-06-07'])
        bolivia = structure_comparison('BOL', PROFILES['BOL'])
        self.assertNotIn('2019-10-20', [r['date'] for r in bolivia['ballots']['first']])
        self.assertTrue(bolivia['context_sources'])

    def test_no_reconstructed_missing_votes(self):
        bad = [('A', '', 40, 4), ('B', '', 50, 5)]
        self.assertIsNone(ballot('XX', '2020-06-06', 'first', bad, 'Official', 'https://example.com', 'archive'))
        # Near-complete published shares can still conceal omitted candidates;
        # re-normalizing those partial votes must not change reported shares.
        partial = [('A', '', 48.431, 57259504), ('B', '', 43.198, 51072345),
                   ('C', '', 4.158, 4915423), ('D', '', 3.044, 3599287),
                   ('E', '', .508, 600955), ('F', '', .473, 559708),
                   ('G', '', .069, 81129), ('H', '', .039, 45620),
                   ('I', '', .022, 25625), ('J', '', .014, 16604)]
        self.assertIsNone(ballot('BRA', '2022-10-02', 'first', partial, 'Archive', 'https://example.com', 'archive'))
        brazil = structure_comparison('BRA', PROFILES['BRA'])
        result = next(r for r in brazil['ballots']['first'] if r['date'] == '2022-10-02')
        self.assertEqual(result['candidate_vote_denominator'], 118229719)
        self.assertEqual(len(result['candidates']), 11)
        self.assertNotIn('map_href', result)
        self.assertIn('omits Léo Péricles', brazil['note'])
        uruguay = structure_comparison('URY', PROFILES['URY'])
        result = next(r for r in uruguay['ballots']['first'] if r['date'] == '2024-10-27')
        self.assertEqual(result['candidate_vote_denominator'], 2324147)
        self.assertEqual(len(result['candidates']), 11)
        self.assertNotIn('map_href', result)
        self.assertIn('referendum-only ballots are excluded', uruguay['note'])
        for country, rows in PROFILES.items():
            if country in {'ARG', 'MEX'}:
                continue
            data = structure_comparison(country, rows)
            ballots = data['ballots']
            for pair in data['pairs']:
                stage = pair['stage']
                members = {x['date']: x for x in ballots[stage]}
                self.assertTrue(pair['older'] in members and pair['newer'] in members)
                self.assertLess(pair['older'], pair['newer'])
                for row in members.values():
                    self.assertEqual(row['stage'], stage)
                    self.assertEqual(sum(x['votes'] for x in row['candidates']), row['candidate_vote_denominator'])
                    self.assertNotIn('turnout', row)


if __name__ == '__main__':
    unittest.main()
