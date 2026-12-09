"""Bolivia runoff keyboard, reflow and comparison journeys."""
import os
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), headless=True)
    for width in (320, 390, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=False)
        page.goto(base + '/countries/bol/runoff-2025', wait_until='networkidle')
        detail = page.locator('#overseas-2'); detail.locator('summary').focus(); page.keyboard.press('Enter')
        assert detail.evaluate('(e) => e.open') and detail.get_by_text('Buenos Aires').is_visible()
        assert detail.get_by_text('32,151').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert detail.locator('table').evaluate('(e) => e.scrollWidth <= e.clientWidth')
        page.close()
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.goto(base + '/compare-countries?first=BOL', wait_until='networkidle')
    assert page.locator('#cc-first').input_value() == 'BOL'
    page.get_by_role('link', name='2025 presidential runoff departments and overseas').click()
    page.get_by_role('heading', name='2025 presidential runoff').wait_for(state='visible')
    page.screenshot(path='/tmp/atlas-bolivia-runoff-390.png', full_page=True)
    browser.close()
print('Bolivia runoff keyboard, responsive and comparison checks passed')
