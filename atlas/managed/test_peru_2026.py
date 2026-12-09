"""Peru's 2026 proclamation and geographic exports stay consistent."""
import csv
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from comparison.cross_country import comparison_rows
from comparison.regional import ballot_html, peru_2026_ballots, structure_comparison
from peru_2026 import load_peru_2026, load_peru_2026_runoff

PUBLIC = Path(__file__).parent / 'public'


class Peru2026Test(unittest.TestCase):
    def test_official_totals_and_geographic_accounting(self):
        d = load_peru_2026()
        self.assertEqual((len(d['areas']), len(d['parties'])), (30, 36))
        self.assertEqual((sum(d['national']), d['national'][:2]), (16738039, [2877678, 2015114]))
        amazonas = d['areas'][0]
        self.assertEqual((amazonas['name'], sum(amazonas['votes']), amazonas['votes'][:2]),
                         ('Amazonas', 163482, [28403, 59302]))
        self.assertEqual(sum(a['cast'] for a in d['areas']), 20167745)
        with TemporaryDirectory() as tmp:
            d['areas'][0]['votes'][0] += 1
            p = Path(tmp) / 'bad.json'
            p.write_text(json.dumps(d))
            with patch('peru_2026.DATA', p), self.assertRaises(ValueError):
                load_peru_2026()

    def test_comparisons_and_newer_record_guard(self):
        first, runoff = peru_2026_ballots()
        self.assertEqual(first['candidate_vote_denominator'], 16738039)
        self.assertEqual(first['detail_href'], '/countries/per/presidential-2026')
        self.assertNotIn('map_href', first)
        self.assertIn('Explore first-round areas', ballot_html(first))
        self.assertNotIn('Open archive result', ballot_html(first))
        self.assertEqual(runoff['candidate_vote_denominator'], 18397151)
        self.assertEqual(runoff['candidates'][0]['votes'], 9223396)
        self.assertIn('Explore runoff areas', ballot_html(runoff))
        votes = json.loads((PUBLIC / 'regional-votes.json').read_text())
        row = next(r for r in comparison_rows(votes) if r['code'] == 'PER')
        self.assertEqual(row['ballot']['date'], '2026-04-12')
        self.assertIn('organizations rather than candidates', row['note'])
        self.assertEqual(structure_comparison('PER', votes['PER'])['ballots']['runoff'][-1]['date'], '2026-06-07')
        votes['PER']['pres'].append({'date': '2031-04-13', 'first': [['Unknown', '', 100, 1]], 'src': 'Unknown'})
        self.assertIsNone(next(r for r in comparison_rows(votes) if r['code'] == 'PER')['ballot'])

    def test_published_paths_and_downloads(self):
        folder = PUBLIC / 'countries/per'
        data = json.loads((folder / 'presidential-2026.json').read_text())
        with (folder / 'presidential-2026.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 30 * 36)
        self.assertEqual(sum(int(r['votes']) for r in rows), 16738039)
        self.assertEqual(len({r['area'] for r in rows}), 30)
        page = (folder / 'presidential-2026.html').read_text()
        self.assertIn('votes for the excluded PTE-Perú ticket to invalid ballots', page)
        self.assertIn('id="runoff"', page)
        runoff = json.loads((folder / 'presidential-2026-runoff.json').read_text())
        with (folder / 'presidential-2026-runoff.csv').open(encoding='utf-8', newline='') as f:
            runoff_rows = list(csv.DictReader(f))
        self.assertEqual(len(runoff_rows), 60)
        self.assertEqual(sum(int(r['votes']) for r in runoff_rows), 18397151)
        self.assertEqual(runoff['areas'][24]['votes'], [143122, 129181])
        self.assertEqual(len(data['areas']), 30)
        profile = (PUBLIC / 'countries/per.html').read_text()
        self.assertIn('2026-04-12', profile)
        self.assertIn('/countries/per/presidential-2026', profile)
        coverage = json.loads((PUBLIC / 'coverage.json').read_text())
        peru = next(r for r in coverage['latin_america'] if r['code'] == 'PER')
        self.assertIn('/countries/per/presidential-2026', [r['url'] for r in peru['local_results']])
        timeline = json.loads((PUBLIC / 'timelines/per.json').read_text())
        events = {(r['date'], r['type']): r for r in timeline['events']}
        self.assertEqual(events[('2026-04-12', 'presidential')]['href'], '/countries/per/presidential-2026')
        self.assertIn('50.135%', events[('2026-06-07', 'runoff')]['note'])
        self.assertEqual(events[('2026-06-07', 'runoff')]['href'], '/countries/per/presidential-2026#runoff')

    def test_runoff_accounting_rejects_corruption(self):
        d = load_peru_2026_runoff()
        self.assertEqual((len(d['areas']), d['national']), (30, [9223396, 9173755]))
        self.assertEqual(d['areas'][0]['votes'], [69220, 125555])
        self.assertEqual(sum(a['cast'] for a in d['areas']), 19683383)
        with TemporaryDirectory() as tmp:
            d['areas'][0]['votes'][0] += 1
            p = Path(tmp) / 'bad.json'
            p.write_text(json.dumps(d))
            with patch('peru_2026.RUNOFF_DATA', p), self.assertRaises(ValueError):
                load_peru_2026_runoff()
