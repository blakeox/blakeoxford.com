"""Exercise 2022 district detail and the 2022–2026 comparison."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8281'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width, js in ((390, True), (1440, True), (390, False)):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=js)
        page.goto(base + '/countries/cri/presidential-2022')
        expect(page.locator('.cri-province')).to_have_count(7)
        guanacaste = page.locator('.cri-province').filter(has=page.get_by_text('GUANACASTE ·', exact=False))
        guanacaste.locator('summary').first.focus(); page.keyboard.press('Enter')
        hojancha = guanacaste.locator('.cri-canton').filter(has=page.get_by_text('HOJANCHA · 3,583 valid votes'))
        hojancha.locator('summary').first.focus(); page.keyboard.press('Enter')
        matambu = hojancha.locator('.cri-district').filter(has=page.get_by_text('MATAMBÚ · 366 valid votes'))
        matambu.locator('summary').first.focus(); page.keyboard.press('Enter')
        expect(matambu).to_contain_text('366 valid')
        expect(page.get_by_role('link', name='Explore 2026 areas')).to_have_attribute('href', '/countries/cri/presidential-2026')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        if width == 390 and js: page.screenshot(path='/tmp/atlas-cr-2022.png')
        page.goto(base + '/compare/cri')
        expect(page.get_by_text('2022 first-round return identifies parties', exact=False)).to_be_visible()
        expect(page.get_by_role('link', name='Explore first-round areas')).to_have_count(2)
        expect(page.get_by_text('2,094,816', exact=False).first).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        page.close()
    browser.close()
print('Costa Rica 2022 district journey and 2022–2026 comparison passed.')
