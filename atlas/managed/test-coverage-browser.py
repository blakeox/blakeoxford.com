"""Exercise coverage and geographic links across responsive and no-JS views."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 768, 901, 1024, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844})
        assert page.goto(base + '/coverage').ok
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        if width <= 900:
            expect(page.locator('.atlas-coverage-cards details')).to_have_count(23)
            item = page.locator('.atlas-coverage-cards details').filter(has=page.get_by_text('Paraguay', exact=True))
            item.locator('summary').focus()
            page.keyboard.press('Enter')
            expect(item.get_by_role('link', name='Departmental elections')).to_be_visible()
            expect(item).to_contain_text('Congressional dates:')
            expect(item).to_contain_text('Party seat tables:')
            expect(item).to_contain_text('History:')
            assert item.get_by_role('link', name='Departmental elections').get_attribute('href') == '/countries/pry/departments'
            item.get_by_role('link', name='Departmental elections').click()
            expect(page.get_by_role('heading', level=1)).to_contain_text('Departmental')
        else:
            table = page.get_by_role('table', name='Indexed datasets and coverage by country')
            expect(table).to_be_visible()
            assert page.locator('.atlas-coverage-scroll').evaluate('(element) => element.scrollWidth <= element.clientWidth + 1')
            expect(table.get_by_role('rowheader', name='Paraguay').locator('..').get_by_role('link', name='Departmental elections')).to_be_visible()
        if width == 390:
            page.goto(base + '/coverage')
            page.screenshot(path='/tmp/atlas-coverage-revised-390.png', full_page=True)
        page.close()
    page = browser.new_page(java_script_enabled=False, viewport={'width': 390, 'height': 844})
    assert page.goto(base + '/coverage').ok
    item = page.locator('.atlas-coverage-cards details').filter(has=page.get_by_text('Haiti', exact=True))
    item.locator('summary').click()
    expect(item.get_by_text('Not indexed', exact=True).first).to_be_visible()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    expect(page.get_by_role('link', name='Constituency votes and seats')).to_have_attribute('href', '/world/gnb#constituencies')
    expect(page.get_by_role('link', name='Reported constituency seats')).to_have_attribute('href', '/world/stp#constituencies')
    browser.close()
print('Coverage navigation, local-result links, responsive layout and no-JavaScript access passed.')
