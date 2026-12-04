"""Test the Uruguay department drilldown and downloads against a local Atlas server."""
import os
import sys

from playwright.sync_api import sync_playwright, expect

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8797'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=False)
        assert page.goto(base + '/countries/ury').ok
        page.get_by_role('link', name='Uruguay departmental elections', exact=True).click()
        expect(page.get_by_role('heading', name='Uruguay’s departmental elections')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), width
        summary = page.locator('details summary').get_by_text('Río Negro', exact=True)
        summary.focus()
        summary.press('Enter')
        section = page.locator('details[open]')
        expect(section).to_have_count(1)
        expect(section.get_by_role('table', name='Río Negro · 2025 board')).to_contain_text('Frente Amplio')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), width
        for link in ('Download CSV', 'Download JSON'):
            with page.expect_download() as download:
                page.get_by_role('link', name=link).click()
            assert download.value.failure() is None
        page.close()
    browser.close()
print('Uruguay page, keyboard, downloads and layout passed without JavaScript at 320, 390 and 1280px.')
