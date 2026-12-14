"""Ensure the smaller map payloads expose exact slices of the full archive."""
import json
from pathlib import Path
import unittest

from regional_payloads import VIEW_NAMES

PUBLIC = Path(__file__).resolve().parent / 'public'


class MapPayloadTest(unittest.TestCase):
    def test_view_data_is_complete_and_does_not_repeat_other_elections(self):
        archive = PUBLIC / 'regional-votes.json'
        original = json.loads(archive.read_text(encoding='utf-8'))
        for view in VIEW_NAMES:
            payload = PUBLIC / f'global-map-{view}.json'
            frame = json.loads(payload.read_text(encoding='utf-8'))
            self.assertEqual(list(frame), list(original))
            for code, country in frame.items():
                source = original[code]
                self.assertEqual(country['available'], {mode: bool(source[mode]) for mode in VIEW_NAMES
                                                        if mode != 'context'})
                for field in ('name', 'region', 'note', 'url'):
                    self.assertEqual(country.get(field), source.get(field))
                for mode in VIEW_NAMES:
                    if mode == view and view != 'context':
                        self.assertEqual(country[mode], source[mode])
                    else:
                        self.assertNotIn(mode, country)
        first_load = sum((PUBLIC / name).stat().st_size for name in
                         ('global-map-pres.json', 'regional-geography.json', 'regional-context.json'))
        old_load = archive.stat().st_size + (PUBLIC / 'regional-geography.json').stat().st_size
        self.assertLess(first_load, old_load * .4)
