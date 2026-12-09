"""Costa Rica's 2022 local and 2022–2026 national returns reconcile."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from comparison.regional import structure_comparison
from costa_rica_2022 import load_costa_rica_2022

PUBLIC = Path(__file__).parent / 'public'


class CostaRica2022Test(TestCase):
    def test_source_corrections_and_rollups(self):
        d = load_costa_rica_2022()
        self.assertEqual((d['national']['valid'], d['national']['cast'], d['national']['blank']), (2094816, 2123848, 11367))
        san_jose = d['provinces'][0]
        desamparados = next(c for c in san_jose['cantons'] if c['name'] == 'DESAMPARADOS')
        self.assertEqual((san_jose['blank'], desamparados['blank']), (2799, 405))
        hojancha = d['provinces'][4]['cantons'][-1]
        self.assertEqual(next(x for x in hojancha['districts'] if x['name'] == 'MATAMBÚ')['valid'], 366)
        self.assertEqual(sum(len(c['districts']) for p in d['provinces'] for c in p['cantons']), 488)
        with TemporaryDirectory() as tmp:
            hojancha['districts'][-1]['votes'][0] += 1
            path = Path(tmp) / 'bad.json'; path.write_text(json.dumps(d), encoding='utf-8')
            with patch('costa_rica_2022.DATA', path), self.assertRaises(ValueError):
                load_costa_rica_2022()

    def test_compare_latest_elections_and_guard_mismatch(self):
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())['CRI']
        data = structure_comparison('CRI', votes)
        old, new = data['ballots']['first'][-2:]
        self.assertEqual((old['date'], new['date']), ('2022-02-06', '2026-02-01'))
        self.assertEqual((len(old['candidates']), old['candidate_vote_denominator']), (25, 2094816))
        self.assertEqual((len(new['candidates']), new['candidate_vote_denominator']), (20, 2561343))
        self.assertEqual((old['detail_href'], new['detail_href']), ('/countries/cri/presidential-2022', '/countries/cri/presidential-2026'))
        self.assertTrue(any(p['older'] == old['date'] and p['newer'] == new['date'] for p in data['pairs']))
        record = next(r for r in votes['pres'] if r.get('date') == '2026-02-01')
        record['first'][0][3] += 1
        with self.assertRaises(ValueError):
            structure_comparison('CRI', votes)

    def test_published_outputs(self):
        folder = PUBLIC / 'countries/cri'
        with (folder / 'presidential-2022.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), (1 + 7 + 82 + 488 + 1) * 25)
        self.assertEqual(sum(int(r['votes']) for r in rows if r['level'] == 'national'), 2094816)
        page = (folder / 'presidential-2022.html').read_text()
        self.assertIn('Matambú district is missing', page)
        coverage = json.loads((PUBLIC / 'coverage.json').read_text())
        cri = next(r for r in coverage['latin_america'] if r['code'] == 'CRI')
        self.assertIn('/countries/cri/presidential-2022', [r['url'] for r in cri['local_results']])
