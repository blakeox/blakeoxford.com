"""Verify the country-to-contest-to-district journey on phones and desktop."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8291'
with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width':width, 'height':844}, has_touch=width < 500)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(base)
        page.get_by_role('link', name='Explore the map', exact=True).click()
        picker = page.locator('#map-country-list')
        picker.locator('summary').press('Enter')
        expect(picker.locator('a[href^="/countries/"]')).to_have_count(23)
        picker.get_by_role('link', name='Brazil', exact=True).click()
        expect(page.locator('h1')).to_have_text('Brazil')
        hub = page.get_by_role('navigation', name='On this page')
        hub.get_by_role('link', name='Presidential results').click()
        expect(page.locator('#presidential')).to_be_in_viewport()
        national = page.locator('select[name=pres]')
        first = national.locator('option').first.get_attribute('value')
        expect(page.locator('.ct-result:visible')).to_have_attribute('data-contest', first)
        older = national.locator('option').last.get_attribute('value')
        national.select_option(older)
        expect(page.locator('.ct-result:visible')).to_have_attribute('data-contest', older)
        expect(page.get_by_text('Compare presidential elections over time', exact=True)).to_be_visible()
        hub.get_by_role('link', name='Congressional districts').click()
        expect(page.locator('#districts')).to_be_in_viewport()
        legislative = page.locator('select[name=leg]')
        contest = legislative.locator('option').last.get_attribute('value')
        legislative.select_option(contest)
        page.locator('#ct-district-link').click()
        expect(page.locator('#districts h2')).to_be_in_viewport()
        district = page.locator('#district-picker')
        district.select_option(index=1)
        expect(page.locator('#districts')).to_be_visible()
        page.get_by_role('link', name='Back to Brazil profile').click()
        expect(page.locator('h1')).to_have_text('Brazil')
        expect(legislative).to_have_value(contest)
        expect(page.locator('#districts')).to_be_in_viewport()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert not errors, errors
        page.close()
    page = browser.new_page(viewport={'width':320, 'height':844}, java_script_enabled=False)
    page.goto(base + '/regional')
    page.locator('#map-country-list summary').click()
    page.get_by_role('link', name='Costa Rica', exact=True).click()
    expect(page.locator('h1')).to_have_text('Costa Rica')
    expect(page.get_by_role('link', name='Congressional districts')).to_have_attribute('href', '#districts')
    browser.close()
print('Country finder, presidential history, local election and district return passed at 320, 390 and 1280px; no-JS browsing passed.')
