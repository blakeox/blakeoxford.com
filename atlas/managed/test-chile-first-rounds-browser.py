"""Exercise Chile's first-round journey on narrow screens and without scripts."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=False)
        assert page.goto(base + '/countries/chl/first-rounds').ok
        expect(page.get_by_role('heading', level=1)).to_contain_text('First rounds by region')
        expect(page.get_by_text('Jeannette Jara led the 2025 first round')).to_be_visible()
        region = page.locator('#region-1')
        region.locator('summary').first.focus()
        page.keyboard.press('Enter')
        year = region.locator('.election-disclosure-year').nth(1)
        year.locator('summary').focus()
        page.keyboard.press('Enter')
        expect(year.get_by_role('table', name='Tarapacá · 2025-11-16')).to_be_visible()
        expect(year.get_by_role('row', name='Franco Parisi Fernández')).to_contain_text('64,165')
        expect(page.locator('#region-17')).to_contain_text('Abroad')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert year.locator('table').evaluate('e => e.scrollWidth <= e.clientWidth + 1')
        if width == 390:
            year.scroll_into_view_if_needed()
            page.screenshot(path='/tmp/atlas-chile-first-390.png')
        page.close()
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    assert page.goto(base + '/compare-countries?first=CHL&second=PRT').ok
    card = page.locator('.cc-card[data-country="CHL"]')
    expect(card).to_contain_text('Jeannette Jara Román')
    expect(card).to_contain_text('12,975,034')
    card.get_by_role('link', name='Presidential first rounds by region').click()
    expect(page.get_by_role('heading', level=1)).to_contain_text('First rounds by region')
    page.go_back()
    expect(page.get_by_label('First country')).to_have_value('CHL')
    browser.close()
print('Chile first-round navigation, keyboard and responsive no-JavaScript layout passed.')
