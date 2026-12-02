"""Tests for comparative legislative pages sourced from official allocations."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from comparison.chamber_fallback import CASES, SEATS, build_chamber_fallbacks, comparison_data


class ChamberFallbackTest(unittest.TestCase):
    def setUp(self):
        self.registry = json.loads(SEATS.read_text())

    def test_comparable_allocation_partition(self):
        for code, total in [('BLZ', 31), ('GUY', 65), ('SUR', 51)]:
            with self.subTest(code=code):
                if len(self.registry.get(code, ())) < 2:
                    self.assertIsNone(comparison_data(code, self.registry))
                    continue
                data = comparison_data(code, self.registry)
                self.assertTrue(data)
                for stage in ('earlier', 'later'):
                    allocated = sum(row[stage]['seats_won'] for row in data['matched'])
                    allocated += sum(row['seats_won'] for row in data['unmatched_by_date'][data[stage]['date']])
                    self.assertEqual(allocated, total)
                if code == 'BLZ':
                    self.assertTrue(all(row['seat_change'] == 0 for row in data['matched']))
                if code == 'GUY':
                    self.assertEqual(len(data['matched']), 1)
                    self.assertEqual(data['matched'][0]['seat_change'], 3)
                if code == 'SUR':
                    self.assertIn('nationwide proportional allocation', data['rules_note'])
                    self.assertEqual(len(data['matched']), 6)

    def test_incomplete_and_unsafe_pairs(self):
        old = deepcopy(self.registry['BLZ'])
        old[0]['result_status'] = 'official_provisional'
        self.assertIsNone(comparison_data('BLZ', {'BLZ': old}))
        old[0]['result_status'] = 'official_allocation'
        old[0]['seats_at_stake'] = 29
        with self.assertRaisesRegex(ValueError, 'partial renewal'):
            comparison_data('BLZ', {'BLZ': old})

    def test_static_outputs(self):
        def shell(title, description, route, body, assets):
            return f'<title>{title}</title>{assets}{body}'
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)
            slugs = build_chamber_fallbacks(target, shell)
            expected = {code.lower() for code in CASES if comparison_data(code, self.registry)}
            self.assertEqual(slugs, expected)
            for slug in slugs:
                route = f'/compare/{slug}/congress'
                path = target / route[1:]
                self.assertTrue(path.with_suffix('.json').is_file())
                text = path.with_suffix('.html').read_text()
                self.assertIn('scope="row"', text)
                self.assertIn(f'href="{route}.json"', text)
                self.assertIn('Source', text)
                if slug == 'sur':
                    comparability = text.split('id="chamber-unmatched"', 1)[1].split('</section>', 1)[0]
                    self.assertIn('A20', comparability)
                    self.assertIn('2025', comparability)
                    self.assertNotIn('<ul></ul>', comparability)


if __name__ == '__main__':
    unittest.main()
