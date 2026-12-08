"""Check Portugal's navigation and tables with keyboard, narrow views and no JS."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=False)
        assert page.goto(base + '/iberia/prt').ok
        page.get_by_role('link', name='Constituency results').click()
        expect(page.get_by_role('heading', level=1)).to_have_text('Constituency results')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        page.get_by_role('link', name='Lisboa', exact=True).click()
        district = page.locator('#district-11')
        expect(district.get_by_role('heading', name='Lisboa')).to_be_visible()
        summary = district.locator('summary').first
        summary.focus()
        page.keyboard.press('Enter')
        expect(district.get_by_role('table', name='Lisboa · 2025 legislative election')).to_be_visible()
        expect(district.get_by_role('table').first.get_by_role('rowheader', name='CH CHEGA')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        if width == 390:
            page.screenshot(path='/tmp/atlas-portugal-390.png')
        page.close()
    browser.close()
print('Portugal constituency navigation, keyboard, narrow layout and no-JavaScript access passed.')
