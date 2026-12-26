"""Publish Atlas launcher icons and a feed from the recent election archive."""

from html import unescape
import json
from pathlib import Path
from shutil import copyfile
from xml.etree import ElementTree

from recent import collect

ORIGIN = 'https://atlas.blakeoxford.com'
NAME = 'Latin America Election Atlas'
PUBLIC = Path(__file__).resolve().parents[2] / 'public'
ASSETS = '<link rel="apple-touch-icon" sizes="192x192" href="/apple-touch-icon.png">' \
         '<link rel="manifest" href="/manifest.webmanifest">' \
         '<link rel="alternate" type="application/rss+xml" title="Atlas recent elections" href="/elections.xml">'


def publish_site_tools(target, votes):
    for source, filename in (
        ('favicon.ico', 'favicon.ico'),
        ('assets/images/icon-192x192.png', 'apple-touch-icon.png'),
        ('assets/images/icon-512x512.png', 'atlas-icon-512.png'),
    ):
        copyfile(PUBLIC / source, target / filename)
    manifest = {
        'name': NAME,
        'short_name': 'Election Atlas',
        'id': '/',
        'scope': '/',
        'start_url': '/',
        'display': 'browser',
        'icons': [
            {'src': '/apple-touch-icon.png', 'sizes': '192x192', 'type': 'image/png'},
            {'src': '/atlas-icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
        ],
    }
    (target / 'manifest.webmanifest').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    rss = ElementTree.Element('rss', version='2.0')
    channel = ElementTree.SubElement(rss, 'channel')
    for tag, value in (
        ('title', NAME + ': Recent elections'),
        ('link', ORIGIN + '/elections'),
        ('description', 'Recent elections indexed in the Atlas. Dates refer to contests, not publication.'),
        ('language', 'en'),
    ):
        ElementTree.SubElement(channel, tag).text = value
    seen = set()
    for row in collect(votes)[:30]:
        presidential = row['kind'] == 'pres'
        href = ORIGIN + unescape(row['href']) + ('#details' if presidential else '#districts')
        if href in seen:
            raise ValueError('Duplicate Atlas election feed link')
        seen.add(href)
        item = ElementTree.SubElement(channel, 'item')
        category = 'Presidential' if presidential else 'Lower house'
        ElementTree.SubElement(item, 'title').text = f'{row["country"]}: {row["year"]} {category.lower()} election'
        ElementTree.SubElement(item, 'link').text = href
        ElementTree.SubElement(item, 'guid', isPermaLink='true').text = href
        ElementTree.SubElement(item, 'category').text = category
        stamp = row['date'].isoformat() if row['date'] else str(row['year'])
        source = f' Source: {row["source"]}.' if row['source'] else ''
        ElementTree.SubElement(item, 'description').text = f'Contest date: {stamp}.{source}'
    ElementTree.ElementTree(rss).write(target / 'elections.xml', encoding='utf-8', xml_declaration=True)
    page = target / 'elections.html'
    page.write_text(page.read_text(encoding='utf-8').replace(
        '</head>', ASSETS + '</head>', 1), encoding='utf-8')
    page = target / 'index.html'
    page.write_text(page.read_text(encoding='utf-8').replace(
        '</head>', ASSETS + '</head>', 1), encoding='utf-8')
