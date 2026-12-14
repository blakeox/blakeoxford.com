"""Build Cloudflare static-asset security and fingerprinted-cache rules."""
from base64 import b64encode
from hashlib import sha256
from html.parser import HTMLParser
import re

FINGERPRINTED = re.compile(r'^.+\.[A-Za-z0-9_-]{8,}\.([a-z0-9]+)$')


class InlineScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.content = None
        self.hashes = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and 'src' not in attrs and attrs.get('type', '').lower() in {
            '', 'text/javascript', 'application/javascript', 'module'
        }:
            self.content = []
        if any(name.startswith('on') for name in attrs):
            raise ValueError('Atlas inline event handlers are incompatible with the page CSP')

    def handle_data(self, data):
        if self.content is not None:
            self.content.append(data)

    def handle_endtag(self, tag):
        if tag == 'script' and self.content is not None:
            script = ''.join(self.content).encode()
            self.hashes.add("'sha256-" + b64encode(sha256(script).digest()).decode() + "'")
            self.content = None


def write_asset_headers(target):
    parser = InlineScripts()
    for path in sorted(target.rglob('*.html')):
        parser.feed(path.read_text(encoding='utf-8'))
        parser.close()
        parser.reset()
    scripts = "script-src 'self'"
    if parser.hashes:
        scripts += ' ' + ' '.join(sorted(parser.hashes))
    policy = '; '.join((
        "default-src 'none'", scripts, "style-src 'self' 'unsafe-inline'",
        "img-src 'self' data:", "font-src 'self'", "connect-src 'self'", "manifest-src 'self'", "object-src 'none'",
        "base-uri 'self'", "form-action 'self'", "frame-ancestors 'none'",
    ))
    header = '  Content-Security-Policy: ' + policy
    if len(header) > 1900:
        raise ValueError('Atlas CSP approaches the Cloudflare static header line limit')
    rules = [
        '/*', header, '  X-Content-Type-Options: nosniff', '  X-Frame-Options: DENY',
        '  Referrer-Policy: strict-origin-when-cross-origin',
        '  Strict-Transport-Security: max-age=31536000',
    ]
    for path in sorted((target / 'brand').iterdir()):
        if path.is_file() and path.suffix in {'.woff2', '.avif'} and FINGERPRINTED.fullmatch(path.name):
            rules += ['', f'/brand/{path.name}', '  Cache-Control: public, max-age=31536000, immutable']
    (target / '_headers').write_text('\n'.join(rules) + '\n', encoding='utf-8')
