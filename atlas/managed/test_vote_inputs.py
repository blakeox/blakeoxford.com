"""Guard the regional vote data's single publication path."""
import json
from pathlib import Path
import unittest

from official import apply_official_legislative, apply_official_presidential

MANAGED = Path(__file__).resolve().parent
ATLAS = MANAGED.parent


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


class RegionalVoteInputsTest(unittest.TestCase):
    def test_published_votes_reconcile_with_sources_and_certified_overrides(self):
        base = load(ATLAS / 'styled/regional-votes.json')
        extra = load(ATLAS / 'latam-data/votes-extra.json')
        self.assertEqual(len(base), 19)
        self.assertEqual(set(extra), {'MEX', 'CUB', 'DOM', 'HTI'})
        self.assertFalse(set(base) & set(extra))
        sources = ATLAS / 'latam-data/official'
        geodata = load(MANAGED / 'public/regional-geography.json')
        expected = apply_official_presidential(base | extra, sources)
        expected = apply_official_legislative(expected, sources, geodata)
        published = (MANAGED / 'public/regional-votes.json').read_bytes()
        canonical = (json.dumps(expected, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n').encode()
        self.assertEqual(published, canonical)
