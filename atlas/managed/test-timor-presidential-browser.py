"""Keyboard, narrow-screen and comparison journeys for Timor-Leste."""
import os
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), headless=True)
    for width in (320, 390, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=False)
        page.goto(base + '/world/tls/presidential', wait_until='networkidle')
        detail = page.locator('#area-8'); detail.locator('summary').focus(); page.keyboard.press('Enter')
        assert detail.evaluate('(e) => e.open') and detail.get_by_text('17,106').is_visible()
        assert page.get_by_text('53 short', exact=False).is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        for table in page.locator('table:visible').all():
            assert table.evaluate('(e) => e.scrollWidth <= e.clientWidth')
        page.close()
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.goto(base + '/compare-countries?first=TLS', wait_until='networkidle')
    assert page.locator('#cc-first').input_value() == 'TLS'
    page.get_by_role('link', name='2022 presidential runoff areas').click()
    page.get_by_role('heading', name='Presidential election, 2022').wait_for(state='visible')
    page.screenshot(path='/tmp/atlas-timor-2022-390.png', full_page=True)
    browser.close()
print('Timor-Leste presidential keyboard, responsive and comparison checks passed')
