"""Cross-country comparison keeps dates, sources, and missing coverage explicit."""
import json
from pathlib import Path
import unittest

from comparison.cross_country import build_cross_country, comparison_rows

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
        brazil = next(row for row in rows if row['code'] == 'BRA')['ballot']
        self.assertEqual(brazil['candidate_vote_denominator'], 118229719)
        self.assertEqual(len(brazil['candidates']), 11)
        self.assertEqual(next(c for c in brazil['candidates'] if c['candidate'] == 'LÉO PÉRICLES')['votes'], 53519)
        self.assertEqual(brazil['source']['label'], 'Brazil TSE')
        uruguay = next(row for row in rows if row['code'] == 'URY')['ballot']
        self.assertEqual(uruguay['candidate_vote_denominator'], 2324147)
        self.assertEqual(len(uruguay['candidates']), 11)
        self.assertEqual(next(c for c in uruguay['candidates'] if c['party'] == 'Partido Avanzar Republicano')['votes'], 1909)
        self.assertEqual(uruguay['source']['label'], 'Uruguay INE / Electoral Court')
        argentina = next(row for row in rows if row['code'] == 'ARG')['ballot']
        self.assertEqual(argentina['date'], '2023-10-22')
        self.assertEqual(argentina['source']['label'], 'Argentina CNE')
        self.assertEqual(argentina['source']['url'], 'https://www.electoral.gov.ar/nuevo/paginas/btn/elecc2023.php')
        haiti = next(row for row in rows if row['code'] == 'HTI')['ballot']
        self.assertEqual(haiti['date'], '2016-11-20')
        self.assertEqual(haiti['source']['label'], 'Haiti CEP, final tally')
        self.assertEqual(haiti['candidate_vote_denominator'], 1062839)
        self.assertEqual(haiti['candidates'][0]['votes'], 590927)
        mexico = next(row for row in rows if row['code'] == 'MEX')
        self.assertEqual(mexico['ballot']['date'], '2024-06-02')
        self.assertEqual(mexico['ballot']['source']['label'], 'Mexico INE')
        self.assertNotIn('two methodologically compatible', next(row for row in rows if row['code'] == 'ARG')['reason'] or '')
        self.assertIn('competition', next(row for row in rows if row['code'] == 'NIC')['note'])
        costa_rica = next(row for row in rows if row['code'] == 'CRI')
        if any(item.get('src') == 'Costa Rica TSE, definitive scrutiny' for item in votes['CRI']['pres']):
            self.assertEqual(costa_rica['ballot']['date'], '2026-02-01')

    def test_page_explains_scope_and_links_to_country_detail(self):
        page = (PUBLIC / 'compare-countries.html').read_text()
        self.assertIn('not necessarily each country\'s most recent election', page)
        self.assertIn('Missing records are not zero', page)
        self.assertIn('href="/countries/bra"', page)
        self.assertIn('href="/compare/bra"', page)
        self.assertIn('href="/iberia/esp"', page)
        self.assertIn('No comparable first-round result', page)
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
