"""Responsive, keyboard and comparison journey for Guatemala's local returns."""
import os
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), headless=True)
    for width in (320, 390, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=False)
        page.goto(base + '/countries/gtm/departments', wait_until='networkidle')
        assert page.get_by_text('Preliminary tabulation, not certified').is_visible()
        detail = page.locator('details').filter(has=page.get_by_text('Central District', exact=True))
        detail.locator('summary').focus(); page.keyboard.press('Enter')
        assert detail.evaluate('(e) => e.open') and detail.get_by_text('138,592').is_visible()
        assert detail.get_by_text('377,500').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for table in detail.locator('table').all():
            assert table.evaluate('(e) => e.scrollWidth <= e.clientWidth')
        page.close()
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.goto(base + '/compare-countries?first=GTM', wait_until='networkidle')
    assert page.locator('#cc-first').input_value() == 'GTM'
    page.get_by_role('link', name='2023 preliminary presidential votes by area').click()
    page.get_by_role('heading', name='2023 preliminary votes by area').wait_for(state='visible')
    page.screenshot(path='/tmp/atlas-guatemala-departments-390.png', full_page=True)
    browser.close()
print('Guatemala area navigation, keyboard and responsive no-JavaScript checks passed')
