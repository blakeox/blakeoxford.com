"""Profiles and downloads must agree with reviewed national returns."""
import csv
import json
from pathlib import Path
import unittest

from comparison.regional import (brazil_2022_ballot, chile_ballots, ecuador_ballots, ecuador_first_rounds,
                                 guatemala_2023_ballots, paraguay_2023_ballot, uruguay_2024_ballot)

PUBLIC = Path(__file__).resolve().parents[1] / 'public'


class ReconciledProfilesTest(unittest.TestCase):
    def test_published_profiles_and_downloads_match_reviewed_ballots(self):
        ballots = [brazil_2022_ballot(), uruguay_2024_ballot(), paraguay_2023_ballot(),
                   *guatemala_2023_ballots(), *ecuador_first_rounds(), *ecuador_ballots(),
                   *(item for group in chile_ballots() for item in group)]
        for ballot in ballots:
            with self.subTest(country=ballot['country'], date=ballot['date']):
                slug = ballot['country'].lower()
                with (PUBLIC / 'countries' / f'{slug}-presidential.csv').open(encoding='utf-8', newline='') as source:
                    rows = list(csv.DictReader(source))
                stage = 'first round' if ballot['stage'] == 'first' else 'runoff'
                selected = [row for row in rows if row['date'] == ballot['date'] and row['round'] == stage]
                self.assertEqual(len(selected), len(ballot['candidates']))
                self.assertEqual(sum(int(row['votes']) for row in selected), ballot['candidate_vote_denominator'])
                self.assertEqual(selected[0]['candidate'], ballot['candidates'][0]['candidate'])
                source_label = ballot['source']['label'] + (' (political lists)' if slug == 'pry' else '')
                self.assertEqual(selected[0]['source'], source_label)
                page = (PUBLIC / 'countries' / f'{slug}.html').read_text()
                self.assertIn(ballot['source']['label'], page)
                self.assertIn(ballot['source']['url'].replace('&', '&amp;'), page)
        self.assertIn('<th scope="col">Political list</th>', (PUBLIC / 'countries' / 'pry.html').read_text())
        self.assertIn('2025-02-09', (PUBLIC / 'countries' / 'ecu.html').read_text())
        directory = (PUBLIC / 'countries.html').read_text()
        self.assertIn('Ecuador</strong><span>Records through 2025', directory)

    def test_archived_map_is_not_replaced_with_reconciled_national_counts(self):
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())
        first = next(row for row in votes['GTM']['pres'] if row.get('date') == '2023-06-25')
        self.assertEqual(first['first'][0][3], 881592)
        page = (PUBLIC / 'countries' / 'gtm.html').read_text()
        self.assertIn('The archive map uses different counts', page)
        self.assertIn('888,924', page)


if __name__ == '__main__':
    unittest.main()
