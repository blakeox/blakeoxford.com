"""Exercise profile selection and reconciled national returns across viewports."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        assert page.goto(base + '/countries/gtm').ok
        current = page.locator('.ct-result:not([hidden])')
        expect(current).to_contain_text('888,924')
        expect(current).to_contain_text('2,442,718')
        if width < 700:
            expect(current.locator('.ct-scroll-hint').first).to_be_visible()
            table = current.locator('.ct-table-wrap').first
            table.focus()
            page.keyboard.press('ArrowRight')
            expect(table).to_be_focused()
            page.wait_for_function("document.activeElement.scrollLeft > 0")
        expect(current).to_contain_text('The archive map uses different counts')
        expect(current.get_by_role('link', name='Guatemala TSE final declaration')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert page.goto(base + '/countries/ecu?pres=2025-02-09&map=pres').ok
        expect(page.locator('.ct-alert')).to_contain_text('does not include the 2023 or 2025')
        current = page.locator('.ct-result:not([hidden])')
        map_link = page.locator('[data-country-map]')
        assert 'election=2025-02-09' not in map_link.get_attribute('href')
        expect(current).to_contain_text('4,527,606')
        expect(current).to_contain_text('5,870,618')
        expect(current.get_by_role('link', name='EU election observation mission final report', exact=True)).to_be_visible()
        assert current.get_by_role('link', name='Open the archived map for this election').count() == 0
        selector = page.locator('[data-country-control="pres"]')
        selector.select_option('2023-08-20')
        expect(page.locator('.ct-result:not([hidden])')).to_contain_text('Noboa')
        assert 'election=2023-08-20' not in map_link.get_attribute('href')
        assert 'pres=2023-08-20' not in page.locator('[data-country-view=compare]').get_attribute('href')
        page.reload()
        expect(selector).to_have_value('2023-08-20')
        assert 'election=2023-08-20' not in map_link.get_attribute('href')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        if width == 390:
            page.screenshot(path='/tmp/atlas-profile-ecu-390.png', full_page=True)
        assert not errors, errors
        page.close()
    page = browser.new_page(java_script_enabled=False, viewport={'width': 390, 'height': 844})
    assert page.goto(base + '/countries/gtm').ok
    expect(page.locator('.ct-result').first).to_contain_text('888,924')
    expect(page.locator('.ct-result').first.get_by_role('table').first).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    browser.close()
print('Reconciled profile sources, round selection, reflow and no-JavaScript access passed.')
