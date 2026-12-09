"""Certified Costa Rica geographic returns and publication stay aligned."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from costa_rica_2026 import load_costa_rica_2026

PUBLIC = Path(__file__).parent / 'public'


class CostaRica2026Test(TestCase):
    def test_official_totals_and_discrepant_heredia_rows(self):
        d = load_costa_rica_2026()
        self.assertEqual((d['national']['valid'], d['national']['cast']), (2561343, 2583185))
        self.assertEqual((d['national']['votes'][16], d['national']['votes'][11]), (1243141, 861879))
        heredia = next(p for p in d['provinces'] if p['name'] == 'HEREDIA')
        canton = next(c for c in heredia['cantons'] if c['name'] == 'SAN ISIDRO')
        self.assertEqual(canton['votes'][6], 5)
        self.assertEqual(canton['districts'][0]['votes'][6], 4)
        with TemporaryDirectory() as tmp:
            canton['districts'][0]['votes'][6] += 1
            path = Path(tmp) / 'bad.json'
            path.write_text(json.dumps(d), encoding='utf-8')
            with patch('costa_rica_2026.DATA', path), self.assertRaises(ValueError):
                load_costa_rica_2026()

    def test_exports_and_coverage(self):
        folder = PUBLIC / 'countries/cri'
        data = json.loads((folder / 'presidential-2026.json').read_text())
        with (folder / 'presidential-2026.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), (1 + 7 + 84 + 492 + 1) * 20)
        self.assertEqual(sum(int(r['votes']) for r in rows if r['level'] == 'national'), 2561343)
        self.assertEqual(sum(int(r['votes']) for r in rows if r['level'] == 'district'), 2548807)
        page = (folder / 'presidential-2026.html').read_text()
        self.assertIn('Heredia administrative-district summary sheet has inconsistent', page)
        self.assertIn('3,731,792 electors', page)
        coverage = json.loads((PUBLIC / 'coverage.json').read_text())
        cri = next(r for r in coverage['latin_america'] if r['code'] == 'CRI')
        self.assertIn('/countries/cri/presidential-2026', [r['url'] for r in cri['local_results']])
        self.assertEqual(len(data['provinces']), 7)
        timeline = json.loads((PUBLIC / 'timelines/cri.json').read_text())
        event = next(e for e in timeline['events'] if e['date'] == '2026-02-01' and e['type'] == 'presidential')
        self.assertEqual(event['href'], '/countries/cri/presidential-2026')
        self.assertNotIn('coverage is national only', event['note'])
