"""Profile navigation, mobile fit, downloads and keyboard interaction."""
import os
import sys

from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8797'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(java_script_enabled=False, viewport={'width': width, 'height': 844})
        assert page.goto(base + '/countries/nic').ok
        page.get_by_role('link', name='Caribbean regional councils', exact=True).click()
        expect(page.get_by_role('heading', name='Caribbean regional councils, 2024')).to_be_visible()
        expect(page.locator('[data-country-view="caribbean-councils"]')).to_have_attribute('aria-current', 'page')
        expect(page.get_by_text('90 of 90 directly elected seats')).to_be_visible()
        summary = page.locator('.ni-councils details summary').first
        summary.focus()
        summary.press('Enter')
        expect(page.get_by_role('table', name='North Caribbean Coast · constituency votes')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), width
        for label in ('Download CSV', 'Download JSON'):
            with page.expect_download() as download:
                page.get_by_role('link', name=label).click()
            assert download.value.failure() is None
        page.close()
    browser.close()
print('Nicaragua profile, keyboard, exports and responsive fit passed at 320, 390 and 1280px.')
