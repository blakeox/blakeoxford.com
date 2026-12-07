"""Verify Angola's source-backed national totals and generated public profile."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from world import build_world

HERE = Path(__file__).resolve().parent


class AngolaTest(unittest.TestCase):
    def test_generated_profile_and_export(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp)
            build_world(target, lambda title, desc, route, body, assets: assets + body)
            data = json.loads((target / 'world/ago-2022.json').read_text())
            self.assertEqual(sum(row['votes'] for row in data['parties']), 6272104)
            self.assertEqual(sum(row['seats'] for row in data['parties']), 220)
            self.assertEqual(data['valid'] + data['blank'] + data['invalid'], data['ballots'])
            page = (target / 'world/ago.html').read_text()
            self.assertIn('not a separate presidential ballot', page)
            self.assertIn('SADC election observation report', page)
            self.assertIn('3,209,429', page)
            self.assertIn('commission\'s 0.42%', page)
            self.assertIn('href="/world/ago-2022.json"', page)


if __name__ == '__main__':
    unittest.main()
