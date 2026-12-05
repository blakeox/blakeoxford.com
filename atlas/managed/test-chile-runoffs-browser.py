"""Exercise Chile's country-to-commune navigation without JavaScript."""
import os
import sys

from playwright.sync_api import expect, sync_playwright

base = sys.argv[1]
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(java_script_enabled=False, viewport={'width': width, 'height': 800})
        assert page.goto(base + '/countries/chl').ok
        page.get_by_role('link', name='Chile presidential runoff results by commune').click()
        expect(page.get_by_role('heading', name='Presidential runoffs, 2021 and 2025')).to_be_visible()
        assert page.locator('details.gov-state').count() == 16
        page.locator('#r12 > summary').focus()
        page.keyboard.press('Enter')
        page.locator('#p124 > summary').click()
        page.locator('#c756 > summary').click()
        expect(page.locator('#c756').get_by_text('José Antonio Kast: 53.05% (8,488)', exact=False)).to_be_visible()
        assert page.locator('html').evaluate('(el) => el.scrollWidth <= innerWidth + 1')
        for ext in ('csv', 'json'):
            assert page.request.get(base + '/countries/chl/runoffs.' + ext).ok
        page.close()
    browser.close()
print('Chile commune navigation, keyboard access, responsive widths and exports passed with JavaScript disabled')
