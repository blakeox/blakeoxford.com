"""Coverage links describe built, reachable geographic views."""
import json
from pathlib import Path
import unittest
from urllib.parse import urlsplit

PUBLIC = Path(__file__).resolve().parent / 'public'


class CoverageMatrixTest(unittest.TestCase):
    def test_geographic_links_only_point_to_built_pages(self):
        data = json.loads((PUBLIC / 'coverage.json').read_text())
        rows = {row['code']: row for row in data['latin_america']}
        self.assertEqual(len(rows), 23)
        self.assertIn('preliminary', rows['HTI']['local_results'][0]['label'])
        expected = {'HTI': '/countries/hti/departments', 'PRY': '/countries/pry/departments', 'URY': '/countries/ury/departments',
                    'BRA': '/countries/bra/governors', 'PER': '/countries/per/governors',
                    'CUB': '/countries/cub/municipal', 'ARG': '/local'}
        for code, url in expected.items():
            self.assertIn(url, [entry['url'] for entry in rows[code]['local_results']])
        for row in rows.values():
            for entry in row['local_results']:
                path = urlsplit(entry['url']).path.lstrip('/')
                self.assertTrue((PUBLIC / (path + '.html')).is_file(), entry['url'])
        wider = {row['code']: row for row in data['other_cplp_members']}
        self.assertIsNone(wider['GNQ']['local_results'])
        self.assertEqual(wider['GNB']['local_results']['url'], '/world/gnb#constituencies')
        self.assertEqual(wider['STP']['local_results']['label'], 'Reported constituency seats')
        self.assertIn('Archived legislative constituencies', rows['ECU']['local_results'][0]['label'])


if __name__ == '__main__':
    unittest.main()
