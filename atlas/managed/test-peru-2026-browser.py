"""Exercise both Peru rounds, geographic detail, and no-JavaScript access."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8279'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width, js in ((390, True), (1440, True), (390, False)):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=js)
        page.goto(base + '/countries/per/presidential-2026#runoff')
        expect(page.get_by_role('heading', name='Runoff · 7 June')).to_be_visible()
        runoff = page.locator('#runoff')
        expect(page.locator('#first-round details')).to_have_count(30)
        expect(runoff.locator('details')).to_have_count(30)
        expect(runoff).to_contain_text('Callao is a constitutional province')
        expect(runoff).to_contain_text('18,397,151 valid')
        amazon = runoff.locator('details').filter(has=page.get_by_text('Amazonas · 194,775 valid votes'))
        amazon.locator('summary').focus()
        page.keyboard.press('Enter')
        expect(amazon).to_contain_text('125,555')
        expect(amazon).to_contain_text('69,220')
        overseas = runoff.locator('details').filter(has=page.get_by_text('América · 182,969 valid votes'))
        overseas.locator('summary').click()
        expect(overseas).to_contain_text('121,769')
        expect(page.get_by_role('link', name='Download runoff area CSV')).to_have_attribute('href', '/countries/per/presidential-2026-runoff.csv')
        expect(page.locator('.ct-page details.election-disclosure-region')).to_have_count(60)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        page.close()
    browser.close()
print('Peru first-round and runoff areas, keyboard access, reflow and no-JS passed.')
