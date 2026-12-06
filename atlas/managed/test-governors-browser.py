"""Responsive country-to-state navigation and ballot table functionality."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width':width,'height':800})
        assert page.goto(base+'/countries/bra').ok
        page.get_by_role('link',name='Brazil state governor elections',exact=True).click()
        expect(page.get_by_role('heading',name='Governor elections, 2022')).to_be_visible()
        expect(page.locator('details.gov-state')).to_have_count(27)
        sao=page.locator('#state-SP')
        summary=sao.locator('summary')
        summary.focus()
        page.keyboard.press('Enter')
        expect(sao.get_by_role('heading',name='Runoff · Oct 30')).to_be_visible()
        expect(sao.get_by_role('table')).to_have_count(2)
        expect(sao.get_by_role('rowheader',name='TARCÍSIO')).to_have_count(2)
        page.locator('#state-AC summary').click()
        expect(sao).not_to_have_attribute('open','')
        expect(page.locator('#state-AC').get_by_text('242,100')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert page.request.get(base+'/countries/bra/governors.csv').ok
        assert page.request.get(base+'/countries/bra/governors.json').ok
        page.get_by_role('navigation',name='Governor election year').get_by_role('link',name='2018').click()
        expect(page.get_by_role('heading',name='Governor elections, 2018')).to_be_visible()
        expect(page.locator('details.gov-state')).to_have_count(27)
        page.locator('#state-DF summary').click()
        expect(page.locator('#state-DF').get_by_role('heading',name='Runoff · Oct 28')).to_be_visible()
        expect(page.locator('#state-DF').get_by_text('1,042,574')).to_be_visible()
        expect(page.locator('#state-DF').get_by_role('link',name='2022 result for Federal District')).to_be_visible()
        for ext in ('csv', 'json'):
            assert page.request.get(base+f'/countries/bra/governors-2018.{ext}').ok
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        page.go_back()
        page.go_back()
        expect(page.get_by_role('heading',name='Brazil',exact=True)).to_be_visible()
        page.close()
    page=browser.new_page(java_script_enabled=False)
    assert page.goto(base+'/countries/bra/governors').ok
    page.locator('#state-RR summary').click()
    expect(page.locator('#state-RR').get_by_text('163,167')).to_be_visible()
    page.get_by_role('navigation',name='Governor election year').get_by_role('link',name='2018').click()
    page.locator('#state-BA summary').click()
    expect(page.locator('#state-BA').get_by_text('746 annulled, tallied separately',exact=False)).to_be_visible()
    browser.close()
print('Governor navigation, ballot detail, keyboard, responsive widths and no-JS passed.')
