"""Check the public data and no-JS country-to-local navigation on mobile and desktop."""
import csv
from io import StringIO
import os
import sys

from playwright.sync_api import expect, sync_playwright

base = sys.argv[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN'),args=['--no-sandbox'])
    for width,js in ((320,False),(390,True),(1280,True)):
        page = browser.new_page(viewport={'width':width,'height':780}, java_script_enabled=js)
        errors = []
        page.on('pageerror',lambda error: errors.append(str(error)))
        assert page.goto(base + '/countries/cub').ok
        page.get_by_role('link',name='Local elections',exact=True).press('Enter')
        expect(page.get_by_role('heading',name='Municipal election turnout')).to_be_visible()
        expect(page.get_by_role('link',name='Local elections',exact=True)).to_have_attribute('aria-current','page')
        expect(page.locator('tbody tr')).to_have_count(16)
        expect(page.locator('tbody tr').first).to_contain_text('La Habana')
        expect(page.locator('tfoot')).to_contain_text('89.02%')
        expect(page.locator('tfoot')).to_contain_text('68.56%')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert not errors, errors
        x = page.request.get(base + '/countries/cub/municipal.json').json()
        assert x['office'] == 'municipal delegate'
        assert [r['totals']['cast'] for r in x['cycles']] == [7610183,5728220]
        rows = list(csv.DictReader(StringIO(page.request.get(base + '/countries/cub/municipal.csv').text())))
        assert len(rows) == 32 == len({(r['year'],r['territory']) for r in rows})
        assert all(sum(int(r[k]) for k in ('valid','blank','null'))==int(r['cast']) for r in rows)
        page.close()
    browser.close()
print('Cuba municipal turnout: profile link, table, mobile, no-JS, downloads and totals passed.')
