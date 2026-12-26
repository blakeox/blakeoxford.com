"""Check Atlas bookmark assets and RSS against the published election index."""
import json
from pathlib import Path
import unittest
from urllib.parse import urlsplit
from xml.etree import ElementTree

from recent import collect

PUBLIC = Path(__file__).resolve().parent / 'public'


class AtlasSiteToolsTest(unittest.TestCase):
    def test_linked_icon_and_manifest(self):
        icon = (PUBLIC / 'favicon.ico').read_bytes()
        self.assertEqual(icon[:4], b'\x00\x00\x01\x00')
        manifest = json.loads((PUBLIC / 'manifest.webmanifest').read_text(encoding='utf-8'))
        self.assertEqual(manifest['start_url'], '/')
        for icon in manifest['icons']:
            png = (PUBLIC / icon['src'].lstrip('/')).read_bytes()
            size = int(icon['sizes'].split('x')[0])
            self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
            self.assertEqual(int.from_bytes(png[16:20], 'big'), size)
            self.assertEqual(int.from_bytes(png[20:24], 'big'), size)

    def test_feed_matches_election_archive_without_inventing_publication_dates(self):
        rows = collect(json.loads((PUBLIC / 'regional-votes.json').read_text(encoding='utf-8')))[:30]
        items = ElementTree.parse(PUBLIC / 'elections.xml').findall('./channel/item')
        self.assertEqual(len(items), len(rows))
        self.assertEqual(len({item.findtext('guid') for item in items}), len(items))
        for item, row in zip(items, rows):
            self.assertIn(row['country'], item.findtext('title'))
            self.assertIn('country=' + row['code'], item.findtext('link'))
            self.assertEqual(urlsplit(item.findtext('link')).netloc, 'atlas.blakeoxford.com')
            self.assertIsNone(item.find('pubDate'))
        self.assertIn('href="/elections.xml"', (PUBLIC / 'elections.html').read_text(encoding='utf-8'))
