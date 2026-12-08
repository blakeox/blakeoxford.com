"""Exercise Atlas cross-view navigation and the Iberian peer routes in Chromium."""
import os
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8796'


def no_horizontal_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), page.url


with sync_playwright() as p:
    browser = p.chromium.launch(
        executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'],
    )
    for width in (320, 390, 1051, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 850})
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(base + '/countries/mex?map=pres&pres=2018-07-01')
        views = page.get_by_role('navigation', name='Mexico election views')
        expect(views.locator('[aria-current=page]')).to_have_text('Results')
        views.get_by_role('link', name='View election timeline').click()
        expect(views.locator('[aria-current=page]')).to_have_text('Timeline')
        views.get_by_role('link', name='Congressional elections').click()
        expect(views.locator('[aria-current=page]')).to_have_text('Congress')
        expect(page.get_by_role('heading', name='Seat results by party')).to_be_visible()
        no_horizontal_overflow(page)
        views.get_by_role('link', name='Compare 2018 vs. 2024').click()
        expect(page.get_by_role('heading', name='Mexico', exact=False).first).to_be_visible()
        assert parse_qs(urlsplit(page.url).query)['pres'] == ['2018-07-01']
        page.locator('#turnout [data-mx-sort]').click()
        values = page.locator('#turnout tbody tr').evaluate_all(
            '(rows) => rows.map(row => Number(row.dataset.mxChange))',
        )
        assert len(values) == 32 and values == sorted(values, reverse=True)
        page.get_by_label('Federal entity', exact=True).select_option('15')
        page.get_by_role('link', name='View entity results').click()
        expect(page.locator('#district-15 h2')).to_be_focused()
        assert urlsplit(page.url).fragment == 'district-15'
        no_horizontal_overflow(page)
        page.goto(base + '/iberia')
        page.get_by_role('link', name='Spain', exact=False).first.click()
        expect(page.get_by_role('heading', name='Spain', exact=True)).to_be_visible()
        no_horizontal_overflow(page)
        page.goto(base + '/iberia/prt')
        expect(page.get_by_role('heading', name='Portugal', exact=True)).to_be_visible()
        no_horizontal_overflow(page)
        assert not errors, errors
        page.close()
    page = browser.new_page(java_script_enabled=False, viewport={'width': 390, 'height': 850})
    for route in ('/timelines/mex/congress', '/compare/mex', '/iberia/esp', '/iberia/prt'):
        response = page.goto(base + route)
        assert response and response.status == 200, route
        if route.startswith('/iberia/'):
            page.get_by_text('View seats by party or alliance', exact=True).first.click()
        expect(page.get_by_role('table').first).to_be_visible()
        no_horizontal_overflow(page)
    ledger = page.request.get(base + '/coverage.json').json()
    assert page.goto(base + '/coverage').ok
    expect(page.locator('.atlas-coverage-cards')).to_be_visible()
    expect(page.locator('.atlas-coverage-cards details')).to_have_count(23)
    no_horizontal_overflow(page)
    wider = ledger['other_cplp_members']
    assert {row['code'] for row in wider} == {'AGO', 'CPV', 'GNQ', 'GNB', 'MOZ', 'STP', 'TLS'}
    for row in wider:
        if row['profile']:
            assert page.get_by_role('link', name=row['name'], exact=True).get_attribute('href') == row['profile']
            response = page.request.get(base + row['profile'])
            assert response.status == 200, row['code']
        else:
            expect(page.get_by_text(row['name'], exact=True)).to_be_visible()
            assert row['status'] == 'not_indexed' and row['election_date'] is None
    for row in ledger['latin_america']:

        assert page.goto(base + row['compare']).ok, row['code']
        expect(page.get_by_role('heading', level=1)).to_contain_text('Compare')
        no_horizontal_overflow(page)
        fallback = row.get('legislative_comparison_href')
        if fallback:
            page.get_by_role('link', name='Compare legislative seats instead').click()
            assert urlsplit(page.url).path == fallback
            expect(page.get_by_role('table').first).to_be_visible()
            no_horizontal_overflow(page)
    for row in ledger['iberian_peers']:
        assert page.goto(base + row['compare']).ok
        expect(page.get_by_role('table').first).to_be_visible()
        no_horizontal_overflow(page)
    browser.close()
print('Country navigation, congressional tables, comparison and Iberia passed responsive and no-JS browser checks.')
