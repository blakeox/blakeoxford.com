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


if __name__ == '__main__':
    unittest.main()
