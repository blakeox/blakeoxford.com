"""Smoke the comparison on a running Atlas development server."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8796'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width':width,'height':844}, has_touch=width<500)
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.goto(base+'/countries/arg')
        page.get_by_role('link', name='Compare 2019 vs. 2023').click()
        expect(page.get_by_role('heading', name='Compare elections')).to_be_visible()
        expect(page.locator('.cmp-map svg path')).to_have_count(24)
        page.get_by_label('Map measure').select_option('juntos')
        expect(page.locator('#cmp-caption')).to_have_text('Juntos por el Cambio vote share')
        assert len(set(page.locator('.cmp-map path').evaluate_all('(el) => el.map(e => e.getAttribute("class"))'))) >= 4
        page.get_by_role('button',name='Sort by largest increase').click()
        expect(page.locator('#cmp-sort-heading')).to_have_attribute('aria-sort','descending')
        rows = page.locator('.cmp-table tbody tr')
        changes = [float(x.split()[0]) for x in rows.locator('td:last-child').all_text_contents()]
        assert changes == sorted(changes, reverse=True)
        page.get_by_label('Electoral district', exact=True).select_option('4')
        page.get_by_role('link', name='View district results').click()
        expect(page.locator('#district-4 h2')).to_be_focused()
        expect(page.locator('#district-4')).to_contain_text('2023 · First round')
        expect(page.locator('.cmp-district:visible')).to_have_count(1)
        url = page.url
        assert all(x in url for x in ('metric=juntos','sort=desc','district=4'))
        page.reload()
        expect(page.get_by_label('Electoral district', exact=True)).to_have_value('4')
        expect(page.get_by_label('Map measure')).to_have_value('juntos')
        expect(page.locator('#cmp-sort-heading')).to_have_attribute('aria-sort','descending')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'), page.evaluate("[...document.querySelectorAll('*')].map(e=>[e.tagName,e.id,e.getAttribute('class'),e.getBoundingClientRect().right]).filter(a=>a[3]>innerWidth+1).slice(0,25)")
        assert not errors, errors
        page.close()
    page = browser.new_page(java_script_enabled=False)
    page.goto(base+'/compare')
    expect(page.locator('.cmp-district')).to_have_count(24)
    page.locator('.cmp-table').get_by_role('link', name='Córdoba', exact=True).click()
    assert page.url.endswith('#district-4')
    browser.close()
print('Comparison validated at three widths, with keyboard focus, sorting, shared state and a working no-JS fallback.')
