"""Check all districts, source tallies, and CSV/JSON parity after prepare.py."""
import csv
import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent / 'public'

class ComparisonTest(unittest.TestCase):
    def test_published_metrics(self):
        data = json.loads((PUBLIC / 'compare-argentina.json').read_text())
        rows = data['districts']
        self.assertEqual(set(x['id'] for x in rows), {str(x) for x in range(1, 25)})
        self.assertEqual(data['round'], 'first')
        self.assertIn('not certified', data['notice'])
        winners = {'2019': ('FRENTE DE TODOS', 12473709), '2023': ('UNION POR LA PATRIA', 9645983)}
        for year, (winner, count) in winners.items():
            self.assertEqual(sum(t['votes'] for x in rows for t in x['years'][year]['tickets'] if t['party'] == winner), count)
        with (PUBLIC / 'compare-argentina.csv').open() as f:
            by_key = {(r['district_id'], r['series']): r for r in csv.DictReader(f)}
        self.assertEqual(len(by_key), 48)
        for row in rows:
            for metric, stats in row['metrics'].items():
                for year in ('2019', '2023'):
                    d = row['years'][year]
                    self.assertGreater(d['registeredReported'], d['ballots'])
                    self.assertEqual(sum(t['votes'] for t in d['tickets']), d['positive'])
                    numerator, denominator = (d['ballots'], d['registeredReported']) if metric == 'turnout' else (
                        next(t['votes'] for t in d['tickets'] if t['party'] == 'JUNTOS POR EL CAMBIO'), d['positive'])
                    self.assertAlmostEqual(stats[year], 100 * numerator / denominator, places=5)
                    self.assertEqual(float(by_key[(row['id'], metric)][f'value_{year}_pct']), stats[year])
                self.assertAlmostEqual(stats['changePp'], stats['2023'] - stats['2019'], places=5)
                self.assertEqual(float(by_key[(row['id'], metric)]['change_pp']), stats['changePp'])

if __name__ == '__main__':
    unittest.main()
