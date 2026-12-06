"""Check narrow layouts with an enlarged root font; not an OS text-zoom test."""
import os
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8285'
routes = ('/', '/regional', '/countries', '/countries/bra', '/elections',
          '/timelines', '/timelines/arg', '/compare', '/argentina', '/local',
          '/context', '/iberia')
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 320, 'height': 844})
    for route in routes:
        page.goto(base + route)
        page.add_style_tag(content='html { font-size: 200% !important; }')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), route
    browser.close()
print('Twelve routes reflowed at 320px with a doubled root font.')
