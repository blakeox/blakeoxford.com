"""Check historical dates, distinct categories and source access without client JS."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8822'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(java_script_enabled=False, viewport={'width':width, 'height':844})
        page.goto(base+'/countries/arg')
        page.get_by_role('link', name='Election history since 1826').click()
        expect(page.get_by_role('heading', level=1)).to_have_text('From Congress to the ballot box')
        expect(page.locator('.hist-event')).to_have_count(50)
        expect(page.locator('#hist-1826-02-07')).to_contain_text('Chosen by Congress')
        expect(page.locator('#hist-1854')).to_contain_text('Electoral college')
        page.get_by_role('navigation', name='Historical eras').get_by_role('link', name='Coups, elections and restrictions', exact=False).click()
        expect(page.locator('#interruptions-heading')).to_be_in_viewport()
        expect(page.locator('#hist-1962-03-29')).to_contain_text('not a junta presidency')
        expect(page.locator('#hist-1976-03-24')).to_contain_text('10 Dec 1983')
        expect(page.locator('#hist-1983-10-30')).to_contain_text('7,724,559')
        expect(page.locator('#hist-2003-05-18')).to_contain_text('Vote not held')
        expect(page.locator('#hist-2003-05-18 dl')).to_have_count(0)
        card = page.locator('#hist-2019-10-27')
        card.get_by_text('Sources', exact=True).click()
        expect(card.get_by_role('link',name='DINE: certified 2019 general results')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
        page.close()
    browser.close()
print('Historical timeline passed at 320, 390 and 1280 px without JavaScript.')
