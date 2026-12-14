"""Protect the versioned HTML asset manifest from broken links and stale copies."""
from html.parser import HTMLParser
from pathlib import Path
import re
from unittest import TestCase
from urllib.parse import urljoin, urlsplit

PUBLIC = Path(__file__).resolve().parent / 'public'
TRACKED = re.compile(
    r'/?(?:atlas-(?:menu|home)(?:-compat)?|regional-explorer|recent|countries/profile)-v\d+\.(?:js|css)$'
)


class HtmlAssets(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and attrs.get('src'):
            self.urls.append(attrs['src'])
        if tag == 'link' and attrs.get('rel') == 'stylesheet' and attrs.get('href'):
            self.urls.append(attrs['href'])


class VersionedAssetsTest(TestCase):
    def test_tracked_asset_families_match_published_page_references(self):
        referenced = set()
        for page in PUBLIC.rglob('*.html'):
            parser = HtmlAssets()
            parser.feed(page.read_text(encoding='utf-8'))
            path = '/' + page.relative_to(PUBLIC).with_suffix('').as_posix()
            for url in parser.urls:
                asset = urlsplit(urljoin('https://atlas.example' + path, url))
                if asset.netloc == 'atlas.example' and TRACKED.fullmatch(asset.path):
                    referenced.add(asset.path.lstrip('/'))
        published = {
            file.relative_to(PUBLIC).as_posix() for file in PUBLIC.rglob('*')
            if file.is_file() and TRACKED.fullmatch(file.relative_to(PUBLIC).as_posix())
        }
        self.assertGreaterEqual(len(referenced), 10)
        self.assertEqual(referenced, published)
        self.assertFalse((PUBLIC / 'regional.js').exists())
        self.assertFalse((PUBLIC / 'regional.css').exists())
        for asset in ('regional-explorer-v4.css', 'regional-explorer-v4.js'):
            self.assertIn('/' + asset, (PUBLIC / 'regional.html').read_text(encoding='utf-8'))
