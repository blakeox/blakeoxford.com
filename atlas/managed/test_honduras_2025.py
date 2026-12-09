"""The declaration's incomplete coverage survives each user-facing path."""
import csv
import json
from pathlib import Path
import unittest
from comparison.cross_country import comparison_metrics, comparison_rows, render_card
from comparison.regional import honduras_2025_ballot, structure_comparison, ballot_html

PUBLIC = Path(__file__).parent / 'public'


class HondurasDeclarationTest(unittest.TestCase):
    def test_candidate_totals_and_comparison_scope(self):
        ballot = honduras_2025_ballot()
        self.assertEqual(ballot['candidate_vote_denominator'], 3674476)
        self.assertEqual([c['votes'] for c in ballot['candidates']], [1479822, 1452796, 705428, 29988, 6442])
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())
        row = next(r for r in comparison_rows(votes) if r['code'] == 'HND')
        self.assertEqual(row['ballot']['date'], '2025-11-30')
        self.assertIn('incomplete count', comparison_metrics(row)[0])
        self.assertIn('98.18%', render_card(row))
        series = structure_comparison('HND', votes['HND'])
        self.assertIn('98.18%', series['note'])
        self.assertIn('incomplete count', ballot_html(series['ballots']['first'][-1]))

    def test_profile_and_download_disclose_partial_coverage(self):
        page = (PUBLIC / 'countries' / 'hnd.html').read_text()
        self.assertIn('98.18%', page)
        self.assertIn('1,479,822', page)
        with (PUBLIC / 'countries' / 'hnd-presidential.csv').open(newline='') as source:
            rows = [r for r in csv.DictReader(source) if r['date'] == '2025-11-30']
        self.assertEqual(len(rows), 5)
        self.assertTrue(all('incomplete count' in row['source'] for row in rows))

    def test_newer_unverified_result_is_not_replaced_by_2025(self):
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())
        votes['HND']['pres'].append({'date': '2029-11-25', 'first': [['Unknown', '', 100, 1]], 'src': 'Unknown'})
        row = next(r for r in comparison_rows(votes) if r['code'] == 'HND')
        self.assertIsNone(row['ballot'])
