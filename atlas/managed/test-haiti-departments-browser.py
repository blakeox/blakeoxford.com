"""Responsive and keyboard checks for Haiti's preliminary department results."""
import os
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), headless=True)
    for width in (320, 390, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=False)
        page.goto(base + '/countries/hti/departments', wait_until='networkidle')
        assert page.get_by_text('Preliminary, not final').is_visible()
        detail = page.locator('#department-4'); detail.locator('summary').focus(); page.keyboard.press('Enter')
        assert detail.evaluate('(e) => e.open') and detail.get_by_text('25,874').is_visible()
        assert detail.get_by_text('No candidate (OKENN KANDIDA)').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert detail.locator('table').evaluate('(e) => e.scrollWidth <= e.clientWidth')
        page.close()
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.goto(base + '/compare-countries?first=HTI', wait_until='networkidle')
    assert page.locator('#cc-first').input_value() == 'HTI'
    assert page.get_by_role('link', name='2016 preliminary presidential votes by department').is_visible()
    page.get_by_role('link', name='2016 preliminary presidential votes by department').click()
    page.get_by_role('heading', name='2016 preliminary votes by department').wait_for(state='visible')
    page.screenshot(path='/tmp/atlas-haiti-departments-390.png', full_page=True)
    browser.close()
print('Haiti preliminary department navigation, keyboard, responsive and no-JavaScript checks passed')
