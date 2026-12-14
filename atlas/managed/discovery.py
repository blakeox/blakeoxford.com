"""Write canonical HTML metadata and crawler files for the public build."""
from html import escape
from html.parser import HTMLParser
import json
from urllib.parse import quote
from xml.etree import ElementTree

ORIGIN = 'https://atlas.blakeoxford.com'
SITE_NAME = 'Latin America Election Atlas'
DESCRIPTIONS = {
    '/south-america': 'Explore historical election results and voting trends across South America.',
    '/local': 'Explore Argentina’s 2023 presidential election by province and voting circuit.',
    '/context': 'Explore population, economy and public finance alongside Argentina’s election map.',
}


class Head(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.title = ''
        self.titling = False
        self.description = ''
        self.feed(source.partition('</head>')[0])

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'meta' and attrs.get('name', '').lower() == 'description':
            self.description = attrs.get('content') or ''
        if tag == 'title':
            self.titling = True

    def handle_endtag(self, tag):
        if tag == 'title':
            self.titling = False

    def handle_data(self, data):
        if self.titling:
            self.title += data


class DownloadLinks(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.urls = set()
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            href = dict(attrs).get('href')
            if href:
                self.urls.add(href)


def dataset_distribution(target, route, source):
    # Only describe a dataset when this page visibly links its own published
    # CSV and JSON. Related resources and calendar listings are not datasets.
    if not route.startswith('/countries/'):
        return []
    links = DownloadLinks(source).urls
    formats = {'csv': 'text/csv', 'json': 'application/json'}
    if not all(f'{route}.{ext}' in links and (target / f'{route[1:]}.{ext}').is_file()
               for ext in formats):
        return []
    return [
        {'@type': 'DataDownload', 'contentUrl': f'{ORIGIN}{route}.{ext}', 'encodingFormat': media}
        for ext, media in formats.items()
    ]


def write_discovery(target):
    sitemap = ElementTree.Element('urlset', xmlns='http://www.sitemaps.org/schemas/sitemap/0.9')
    for path in sorted(target.rglob('*.html')):
        route = '/' + quote(path.relative_to(target).with_suffix('').as_posix(), safe='/')
        source = path.read_text(encoding='utf-8')
        if route == '/index':
            route = '/'
        if route == '/404':
            path.write_text(source.replace('</head>', '<meta name="robots" content="noindex"></head>', 1),
                            encoding='utf-8')
            continue
        head = Head(source)
        if not head.title.strip() or '</head>' not in source:
            raise ValueError(f'Missing HTML head for {route}')
        description = head.description or DESCRIPTIONS.get(route)
        if not description:
            raise ValueError(f'Missing description for {route}')
        url = ORIGIN + route
        ElementTree.SubElement(ElementTree.SubElement(sitemap, 'url'), 'loc').text = url
        metadata = [] if head.description else [f'<meta name="description" content="{escape(description, quote=True)}">']
        metadata.append(f'<link rel="canonical" href="{url}">')
        image = ORIGIN + '/social-card.jpg?v=2'
        image_alt = 'Latin America Election Atlas title beside a map of the region'
        for prop, value in (
            ('type', 'website'), ('site_name', SITE_NAME), ('url', url), ('title', head.title.strip()),
            ('description', description), ('image', image), ('image:alt', image_alt),
            ('image:width', '1200'), ('image:height', '630'),
        ):
            metadata.append(f'<meta property="og:{prop}" content="{escape(value, quote=True)}">')
        for name, value in (
            ('card', 'summary_large_image'), ('title', head.title.strip()),
            ('description', description), ('image', image), ('image:alt', image_alt),
        ):
            metadata.append(f'<meta name="twitter:{name}" content="{escape(value, quote=True)}">')
        distribution = dataset_distribution(target, route, source)
        structured = {
            '@context': 'https://schema.org',
            '@type': 'WebSite' if route == '/' else 'WebPage',
            'name': head.title.strip(),
            'url': url,
            'description': description,
        }
        if distribution:
            structured['mainEntity'] = {
                '@type': 'Dataset',
                '@id': url + '#dataset',
                'name': structured['name'],
                'description': description,
                'url': url,
                'distribution': distribution,
            }
        data = json.dumps(structured, ensure_ascii=True).replace('<', '\\u003c')
        metadata.append(f'<script type="application/ld+json">{data}</script>')
        path.write_text(source.replace('</head>', '\n'.join(metadata) + '</head>', 1), encoding='utf-8')
    ElementTree.ElementTree(sitemap).write(target / 'sitemap.xml', encoding='utf-8', xml_declaration=True)
    (target / 'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n', encoding='utf-8')
