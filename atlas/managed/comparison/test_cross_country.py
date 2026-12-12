"""Cross-country comparison keeps dates, sources, and missing coverage explicit."""
import json
from html.parser import HTMLParser
from shutil import copytree
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from comparison.cross_country import build_cross_country, comparison_metrics, comparison_rows
from comparison.legislative_cards import legislative_summaries, summary

PUBLIC = Path(__file__).resolve().parent.parent / 'public'


class CrossCountryTest(unittest.TestCase):
    def test_country_rows_are_sourced_and_missing_is_not_zero(self):
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())
        rows = comparison_rows(votes)
        self.assertEqual({row['code'] for row in rows}, set(votes))
        for row in rows:
            if row['ballot']:
                self.assertTrue(row['ballot']['source']['url'].startswith('https://'))
                self.assertTrue(row['ballot']['date'])
                self.assertGreater(row['ballot']['candidate_vote_denominator'], 0)
        self.assertIsNone(next(row for row in rows if row['code'] == 'CUB')['ballot'])
        guatemala = next(row for row in rows if row['code'] == 'GTM')
        self.assertEqual(guatemala['ballot']['candidate_vote_denominator'], 4212460)
        self.assertEqual(len(guatemala['ballot']['candidates']), 22)
        self.assertEqual(guatemala['ballot']['candidates'][0]['votes'], 888924)
        self.assertIn('56,832', guatemala['note'])
        ecuador_row = next(row for row in rows if row['code'] == 'ECU')
        ecuador = ecuador_row['ballot']
        self.assertEqual(ecuador['date'], '2025-02-09')
        self.assertEqual(ecuador['candidate_vote_denominator'], 10251189)
        self.assertEqual(len(ecuador['candidates']), 16)
        self.assertEqual(ecuador['candidates'][0]['votes'], 4527606)
        self.assertEqual(ecuador['candidates'][1]['votes'], 4510860)
        self.assertIn('4,078', ecuador_row['note'])
        self.assertEqual(ecuador['source']['type'], 'observation_report')
        self.assertEqual(len(ecuador['additional_sources']), 2)
        later_votes = json.loads(json.dumps(votes))
        later_votes['ECU']['pres'].append({'date': '2029-02-11', 'first': [['Incomplete', '', 100, 1]], 'src': 'Unknown'})
        later_ecuador = next(row for row in comparison_rows(later_votes) if row['code'] == 'ECU')
        self.assertIsNone(later_ecuador['ballot'])
        brazil = next(row for row in rows if row['code'] == 'BRA')['ballot']
        self.assertEqual(brazil['date'], '2026-10-04')
        self.assertEqual(brazil['candidate_vote_denominator'], 119300788)
        self.assertEqual(len(brazil['candidates']), 12)
        self.assertEqual(next(c for c in brazil['candidates'] if c['party'] == 'PL')['votes'], 56104503)
        self.assertEqual(brazil['source']['label'], 'Brazil TSE')
        uruguay = next(row for row in rows if row['code'] == 'URY')['ballot']
        self.assertEqual(uruguay['candidate_vote_denominator'], 2324147)
        self.assertEqual(len(uruguay['candidates']), 11)
        self.assertEqual(next(c for c in uruguay['candidates'] if c['party'] == 'Partido Avanzar Republicano')['votes'], 1909)
        self.assertEqual(uruguay['source']['label'], 'Uruguay INE / Electoral Court')
        paraguay_row = next(row for row in rows if row['code'] == 'PRY')
        paraguay = paraguay_row['ballot']
        self.assertEqual(paraguay['date'], '2023-04-30')
        self.assertEqual(paraguay['candidate_vote_denominator'], 2939087)
        self.assertEqual(len(paraguay['candidates']), 13)
        self.assertEqual(paraguay['candidates'][0]['candidate'], 'Partido Colorado')
        self.assertEqual(paraguay['candidates'][0]['votes'], 1291209)
        self.assertEqual(paraguay['candidates'][1]['votes'], 830302)
        self.assertIn('Labels identify lists', paraguay_row['note'])
        self.assertEqual(paraguay['source']['label'], 'Paraguay TSJE definitive count')
        argentina = next(row for row in rows if row['code'] == 'ARG')['ballot']
        self.assertEqual(argentina['date'], '2023-10-22')
        self.assertEqual(argentina['source']['label'], 'Argentina CNE')
        self.assertEqual(argentina['source']['url'], 'https://www.electoral.gov.ar/nuevo/paginas/btn/elecc2023.php')
        haiti = next(row for row in rows if row['code'] == 'HTI')['ballot']
        self.assertEqual(haiti['date'], '2016-11-20')
        self.assertEqual(haiti['source']['label'], 'Haiti CEP, final tally')
        self.assertEqual(haiti['candidate_vote_denominator'], 1062839)
        self.assertEqual(haiti['candidates'][0]['votes'], 590927)
        chile = next(row for row in rows if row['code'] == 'CHL')['ballot']
        self.assertEqual((chile['date'], chile['candidates'][0]['candidate'], chile['candidate_vote_denominator']),
                         ('2025-11-16', 'Jeannette Jara Román', 12975034))
        mexico = next(row for row in rows if row['code'] == 'MEX')
        self.assertEqual(mexico['ballot']['date'], '2024-06-02')
        self.assertEqual(mexico['ballot']['source']['label'], 'Mexico INE')
        self.assertNotIn('two methodologically compatible', next(row for row in rows if row['code'] == 'ARG')['reason'] or '')
        self.assertIn('competition', next(row for row in rows if row['code'] == 'NIC')['note'])
        costa_rica = next(row for row in rows if row['code'] == 'CRI')
        if any(item.get('src') == 'Costa Rica TSE, definitive scrutiny' for item in votes['CRI']['pres']):
            self.assertEqual(costa_rica['ballot']['date'], '2026-02-01')

    def test_legislative_summaries_preserve_election_scope(self):
        rows = legislative_summaries(PUBLIC)
        self.assertEqual(rows['ARG']['date'], '2025-10-26')
        self.assertEqual((rows['ARG']['leader_seats'], rows['ARG']['contested'], rows['ARG']['chamber_size']), (64, 127, 257))
        self.assertIn('provisional', rows['ARG']['status'].lower())
        self.assertEqual((rows['AGO']['leader_seats'], rows['AGO']['contested']), (124, 220))
        self.assertEqual((rows['STP']['leader_seats'], rows['STP']['contested']), (24, 55))
        self.assertEqual((rows['MOZ']['leader_seats'], rows['MOZ']['contested']), (171, 250))
        self.assertEqual(rows['STP']['status'], 'Reported seat allocation')
        self.assertIn('local press', rows['STP']['note'])
        self.assertEqual(rows['ESP']['date'], '2023-07-23')
        self.assertIn('awaiting certification', rows['ESP']['note'])
        self.assertNotIn('CUB', rows)
        tied = summary('2023-01-01', 'Assembly', 10, 10, [('A', 5), ('B', 5)], 'Official', 'Source', 'https://example.org')
        self.assertEqual(tied['leaders'], ['A', 'B'])
        with self.assertRaises(ValueError):
            summary('2023-01-01', 'Assembly', 10, 10, [('A', 9)], 'Official', 'Source', 'https://example.org')

    def test_equatorial_guinea_summary_appears_when_its_profile_is_indexed(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            copytree(PUBLIC / 'world', target / 'world')
            (target / 'world' / 'gnq-2022.json').write_text(json.dumps({
                'date': '2022-11-20', 'government_source': 'https://example.org/result',
                'seat_results': [{'office': 'Chamber of Deputies', 'elected': 100, 'pdge_allies': 100}]}))
            row = legislative_summaries(target)['GNQ']
            self.assertEqual((row['leader_seats'], row['contested']), (100, 100))
            self.assertIn('contested', row['note'])

    def test_snapshot_preserves_round_and_partial_chamber_scope(self):
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())
        row = next(row for row in comparison_rows(votes) if row['code'] == 'ARG')
        row['legislature'] = legislative_summaries(PUBLIC)['ARG']
        metrics = comparison_metrics(row)
        self.assertEqual(metrics[0], '2023-10-22')
        self.assertIn('64 of 127 seats contested; 257 in full chamber', metrics[7])
        no_ballot = {'ballot': None, 'legislature': None}
        self.assertEqual(comparison_metrics(no_ballot), ['Not comparable in this view'] * 5 + ['Not indexed'] * 4)

    def test_every_card_matches_the_coverage_ledger(self):
        class LocalLinks(HTMLParser):
            def __init__(self):
                super().__init__()
                self.country = None
                self.in_local = False
                self.links = {}

            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == 'li' and 'data-country' in attrs:
                    self.country = attrs['data-country']
                    self.links[self.country] = []
                if tag == 'section' and attrs.get('class') == 'cc-local':
                    self.in_local = True
                if tag == 'a' and self.in_local:
                    self.links[self.country].append(attrs['href'])

            def handle_endtag(self, tag):
                if tag == 'section' and self.in_local:
                    self.in_local = False

        parser = LocalLinks()
        parser.feed((PUBLIC / 'compare-countries.html').read_text())
        coverage = json.loads((PUBLIC / 'coverage.json').read_text())
        expected = {r['code']: [item['url'] for item in r['local_results']] for r in coverage['latin_america']}
        expected.update({r['code']: ([r['local_results']['url']] if r['local_results'] else []) + [item['url'] for item in r.get('additional_local_results', [])] for r in coverage['other_cplp_members']})
        expected.update({r['code']: [r['local_results']] if r['local_results'] else [] for r in coverage['iberian_peers']})
        self.assertEqual(parser.links, expected)
        self.assertIn('/iberia/prt/constituencies', parser.links['PRT'])
        self.assertIn('/countries/pry/departments', parser.links['PRY'])
        self.assertEqual(parser.links['AGO'], [])

    def test_page_explains_scope_and_links_to_country_detail(self):
        page = (PUBLIC / 'compare-countries.html').read_text()
        self.assertIn('not necessarily each country\'s most recent election', page)
        self.assertIn('Missing records are not zero', page)
        self.assertIn('Presidential votes and legislative seats are separate measures', page)
        self.assertIn('64 of 127 seats contested', page)
        self.assertIn('257 seats in full chamber', page)
        self.assertIn('Seat allocation reported by local press', page)
        self.assertIn('The indexed 2023 Assembly ballot had one nominated candidate per seat', page)
        self.assertIn('href="/countries/bra"', page)
        self.assertIn('href="/compare/bra"', page)
        self.assertIn('href="/iberia/esp"', page)
        self.assertIn('No comparable presidential first-round result', page)
        self.assertIn('data-country="ESP"', page)
        self.assertIn('data-country="PRT"', page)
        self.assertIn('data-country="AGO"', page)
        self.assertIn('href="/world/ago#results"', page)
        self.assertIn('data-country="TLS"', page)
        self.assertIn('href="/world/tls#results"', page)
        self.assertIn('data-country="GNQ"', page)
        self.assertIn('href="/world/gnq#accounting"', page)
        self.assertIn('data-country="STP"', page)
        self.assertIn('href="/world/stp#constituencies"', page)
        self.assertIn('data-country="GNB"', page)
        self.assertIn('href="/world/gnb#constituencies"', page)
        self.assertIn('data-country="MOZ"', page)
        self.assertIn('6,777,113', page)
        self.assertIn('Court-validated result was contested', page)
        self.assertIn('data-country="CPV"', page)
        self.assertIn('href="/world/cpv#constituencies"', page)


if __name__ == '__main__':
    unittest.main()
