"""Exercise Costa Rica's province-to-district journey on desktop and mobile."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8280'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width, js in ((390, True), (1440, True), (390, False)):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=js)
        page.goto(base + '/countries/cri/presidential-2026')
        expect(page.get_by_role('heading', name='2026 presidential votes by area')).to_be_visible()
        expect(page.locator('.cri-province')).to_have_count(7)
        heredia = page.locator('.cri-province').filter(has=page.get_by_text('HEREDIA · 284,433 valid votes'))
        heredia.locator('summary').first.focus()
        page.keyboard.press('Enter')
        canton = heredia.locator('.cri-canton').filter(has=page.get_by_text('SAN ISIDRO · 14,207 valid votes'))
        canton.locator('summary').first.focus()
        page.keyboard.press('Enter')
        district = canton.locator('.cri-district').filter(has=page.get_by_text('SAN ISIDRO · 6,691 valid votes'))
        district.locator('summary').first.focus()
        page.keyboard.press('Enter')
        expect(district.get_by_role('row', name='ESPERANZA NACIONAL')).to_contain_text('4')
        expect(district.get_by_role('row', name='PUEBLO SOBERANO')).to_contain_text('2,528')
        expect(page.get_by_role('link', name='Download all areas as CSV')).to_have_attribute('href', '/countries/cri/presidential-2026.csv')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        if width == 390 and js:
            page.screenshot(path='/tmp/atlas-costa-rica-2026.png')
        page.close()
    browser.close()
print('Costa Rica province, canton and district journey, keyboard, reflow and no-JS passed.')
