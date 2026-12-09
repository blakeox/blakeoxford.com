"""Official presidential counts, source caveats and published navigation."""
import csv
import json
from pathlib import Path
import unittest
from presidential_results import load_results, validate_area

PUBLIC = Path(__file__).parent / 'public'


class PresidentialResultsTest(unittest.TestCase):
    def test_official_counts_and_geography(self):
        cv, pt = load_results()
        self.assertEqual(cv['national']['valid'], 129181)
        self.assertEqual(cv['national']['votes'][2], 82621)
        self.assertEqual(len(cv['areas']), 13)
        self.assertEqual(sum(a['overseas'] for a in cv['areas']), 3)
        maio = next(a for a in cv['areas'] if a['name'] == 'Maio')
        self.assertGreater(maio['votes'][4], maio['votes'][2])
        south = next(a for a in cv['areas'] if a['name'] == 'Santiago Sul')
        self.assertEqual(south['valid'] + south['blank'] + south['invalid'] - south['cast'], 1)
        self.assertEqual([r['valid'] for r in pt['rounds']], [5642696, 5240563])
        self.assertEqual(pt['rounds'][1]['candidates'][0][1], 3502613)
        with self.assertRaises(ValueError):
            validate_area({**south, 'cast': south['cast'] - 1}, 6, 1)
        with self.assertRaises(ValueError):
            validate_area({**south, 'votes': [v + 1 for v in south['votes']]}, 6, 1)

    def test_export_and_comparison_links(self):
        cv, _ = load_results()
        with (PUBLIC / 'world/cpv/presidential.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 14 * 6)
        national = [r for r in rows if r['scope'] == 'national']
        self.assertEqual(sum(int(r['votes']) for r in national), cv['national']['valid'])
        self.assertEqual(len([r for r in rows if r['scope'] == 'overseas']), 18)
        page = (PUBLIC / 'compare-countries.html').read_text()
        for text in ('/world/cpv/presidential', '/iberia/prt/presidential', '129,181', '5,642,696'):
            self.assertIn(text, page)
        self.assertIn('one-ballot', (PUBLIC / 'world/cpv/presidential.html').read_text())
        self.assertIn('5,347 valid votes', (PUBLIC / 'iberia/prt/presidential.html').read_text())

if __name__ == '__main__':
    unittest.main()
