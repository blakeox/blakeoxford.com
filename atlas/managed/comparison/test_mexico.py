"""Verify Mexico source arithmetic, routes, and cross-format parity after prepare.py."""
import csv
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest

PUBLIC = Path(__file__).resolve().parents[1] / 'public'


class ComparisonPage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.details = set()
        self.hrefs = set()
        self.rows = 0

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == 'article' and attrs.get('id', '').startswith('district-'):
            self.details.add(attrs['id'])
        if tag == 'tr' and 'data-mx-change' in attrs:
            self.rows += 1
        if 'href' in attrs:
            self.hrefs.add(attrs['href'])


class MexicoComparisonTest(unittest.TestCase):
    def test_geography_and_counts(self):
        doc = json.loads((PUBLIC / 'compare-mexico.json').read_text())
        self.assertEqual(doc['round'], 'single')
        self.assertEqual(doc['geography'], 'federal_entity')
        self.assertEqual({r['id'] for r in doc['districts']}, {str(i) for i in range(1, 33)})
        self.assertEqual(doc['districts'][14]['name'], 'Estado de México')
        official = {'2018': (56_611_027, 30_113_483), '2024': (60_115_184, 35_924_519)}
        for y, (ballots, votes) in official.items():
            self.assertEqual(sum(r['years'][y]['ballots'] for r in doc['districts']), ballots)
            self.assertEqual(sum(r['years'][y]['morenaLedVotes'] for r in doc['districts']), votes)
        with (PUBLIC / 'compare-mexico.csv').open() as f:
            by_key = {(r['entity_id'], r['series']): r for r in csv.DictReader(f)}
        self.assertEqual(len(by_key), 64)
        for row in doc['districts']:
            for year, ob in row['years'].items():
                self.assertEqual(sum(t['votes'] for t in ob['tickets']) + sum(ob['other'].values()), ob['ballots'])
                self.assertAlmostEqual(row['metrics']['turnout'][year], 100 * ob['ballots'] / ob['registeredReported'], places=5)
                self.assertAlmostEqual(row['metrics']['morena-led'][year], 100 * ob['morenaLedVotes'] / ob['ballots'], places=5)
            for metric, m in row['metrics'].items():
                self.assertAlmostEqual(m['changePp'], m['2024'] - m['2018'], places=5)
                self.assertEqual(m['changePp'], float(by_key[(row['id'], metric)]['change_pp']))

    def test_static_page(self):
        page = ComparisonPage()
        page.feed((PUBLIC / 'compare/mex.html').read_text())
        self.assertEqual(page.details, {f'district-{i}' for i in range(1, 33)})
        self.assertEqual(page.rows, 64)
        self.assertTrue({'/compare-mexico.csv', '/compare-mexico.json', '/compare', '/countries/mex',
                         '/timelines/mex', '/timelines/mex/congress'}.issubset(page.hrefs))


if __name__ == '__main__':
    unittest.main()
