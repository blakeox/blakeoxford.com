"""Country template and shareable election navigation smoke tests."""
import os
import sys
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8797'

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    page = browser.new_page(java_script_enabled=False, viewport={'width': 320, 'height': 844})
    page.goto(base + '/countries/bra')
    results = page.get_by_role('region', name='First round candidate results').first
    results.scroll_into_view_if_needed()
    results.focus()
    expect(results).to_be_focused()
    assert results.evaluate('(el) => el.scrollWidth > el.clientWidth')
    page.keyboard.press('ArrowRight')
    page.wait_for_timeout(500)  # Allow native smooth scrolling with JavaScript disabled.
    assert results.evaluate('(el) => el.scrollLeft > 0')
    assert page.goto(base + '/countries').ok
    countries = page.locator('.ct-directory-region li a').evaluate_all(
        '(links) => links.map(link => link.getAttribute("href"))'
    )
    assert len(countries) == 23
    for country in countries:
        assert page.goto(base + country).ok
        nav = page.locator('.ct-views')
        links = nav.locator('li').all_text_contents()
        core = ['Results', 'Timeline', 'Congress', 'Compare']
        assert [link for link in links if link in core] == core, (country, links)
        expected_details = {
            'arg': ('Santa Fe governors',),
            'bol': ('2025 runoff',),
            'bra': ('State elections', '2026 presidential', '2026 by state', '2026 Senate',
                    '2026 Chamber', '2026 State assemblies'),
            'chl': ('First rounds', 'Runoffs', 'Regional governors'),
            'cri': ('2026 areas', '2022 areas'),
            'cub': ('Local elections',),
            'gtm': ('2023 areas',),
            'guy': ('Regional councils',),
            'hti': ('Departments',),
            'mex': ('2027 state contests',),
            'nic': ('Regional councils',),
            'pan': ('2024 areas',),
            'per': ('Regional governors', '2026 presidential'),
            'pry': ('Departments',),
            'slv': ('Municipal',),
            'blz': ('Municipal',),
            'ury': ('Departments',),
        }
        for label in expected_details.get(country.rsplit('/', 1)[-1], ()):
            assert links.count(label) == 1, (country, label, links)
        expect(nav.locator('[aria-current=page]')).to_have_text('Results')
        for view in ('timeline', 'congress'):
            path = nav.locator(f'[data-country-view={view}]').get_attribute('href')
            assert page.request.get(base + path).ok
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), country
    page.close()

    for width in (320, 390, 1280):
        page = browser.new_page(java_script_enabled=False, viewport={'width': width, 'height': 844})
        assert page.goto(base + '/countries/slv').ok
        page.get_by_role('link', name='Municipal elections', exact=True).click()
        expect(page.get_by_role('heading', name='Municipal elections')).to_be_visible()
        page.get_by_role('link', name='San Salvador Centro', exact=True).click()
        current = page.locator('#municipality-1-4')
        expect(current).to_be_visible()
        expect(current).to_contain_text('96,750')
        predecessor = current.get_by_text('Mejicanos', exact=True)
        predecessor.focus()
        predecessor.press('Enter')
        expect(current.get_by_role('region', name='Mejicanos 2021 results')).to_contain_text('33,032')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), width
        for extension in ('csv', 'json'):
            with page.expect_download() as pending:
                page.get_by_role('link', name='Download ' + extension.upper()).click()
            assert pending.value.suggested_filename == 'municipal.' + extension
        page.close()

    for width in (320, 390, 1280):
        page = browser.new_page(java_script_enabled=False, viewport={'width': width, 'height': 844})
        assert page.goto(base + '/countries/guy').ok
        page.get_by_role('link', name='Regional councils', exact=True).click()
        expect(page.get_by_role('heading', name='Regional Democratic Councils')).to_be_visible()
        expect(page.locator('.ct-views [aria-current=page]')).to_have_text('Regional councils')
        region = page.locator('#region-4 summary')
        region.focus()
        region.press('Enter')
        expect(page.locator('#region-4')).to_have_attribute('open', '')
        expect(page.locator('table[aria-label="2025 party list results"]').nth(3)).to_contain_text('87,028')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), width
        for extension in ('csv', 'json'):
            with page.expect_download() as pending:
                page.get_by_role('link', name='Download ' + extension.upper()).click()
            assert pending.value.suggested_filename == 'regional-councils.' + extension
        page.close()

    for width in (320, 390, 1280):
        page = browser.new_page(java_script_enabled=False, viewport={'width': width, 'height': 844})
        assert page.goto(base + '/countries/blz').ok
        page.get_by_role('link', name='Municipal elections', exact=True).click()
        page.get_by_role('link', name='San Ignacio/Santa Elena', exact=True).click()
        target = page.locator('.blz-split:visible')
        expect(target).to_contain_text('4,259')
        expect(target).to_contain_text('55.7%')
        details = target.locator('summary').last
        details.focus()
        details.press('Enter')
        expect(details.locator('..')).to_have_attribute('open', '')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), width
        with page.expect_download() as pending:
            page.get_by_role('link', name='Download JSON').click()
        assert pending.value.suggested_filename == 'municipal.json'
        page.get_by_role('link', name='2027 date').click()
        expect(page.locator('#blz-municipal')).to_contain_text('Authority-announced date')
        page.close()

    for width in (320, 390, 1280):
        page = browser.new_page(java_script_enabled=False, viewport={'width': width, 'height': 844})
        assert page.goto(base + '/countries/pry').ok
        page.get_by_role('link', name='Paraguay departmental elections', exact=True).click()
        expect(page.get_by_role('heading', name='Departmental elections')).to_be_visible()
        expect(page.locator('.ct-views [aria-current=page]')).to_have_text('Departments')
        central = page.locator('#pry-department-11')
        expect(central).to_have_attribute('open', '')
        for summary in central.locator('details summary').all():
            summary.focus()
            summary.press('Enter')
        expect(central).to_contain_text('343,049')
        expect(central.get_by_role('link', name='Signed result table')).to_have_count(4)
        expect(central).to_contain_text('314,026')
        expect(central.get_by_role('heading', name='2018')).to_be_visible()
        expect(central.get_by_role('heading', name='2023')).to_be_visible()
        expect(page.locator('#pry-department-1 > summary')).to_have_text('Concepción')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), width
        for extension in ('csv', 'json'):
            with page.expect_download() as pending:
                page.get_by_role('link', name='Download ' + extension.upper()).click()
            assert pending.value.suggested_filename == 'departments.' + extension
        page.close()

    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844})
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.goto(base + '/countries/mex')
        nav = page.get_by_role('navigation', name='Mexico election views')
        expect(nav.locator('[data-country-view=compare]')).to_have_attribute('href', '/compare/mex')
        pres = page.locator('[data-country-control=pres]')
        pres.select_option('2018-07-01')
        expect(nav.locator('[data-country-view=timeline]')).to_have_attribute(
            'href', '/timelines/mex?pres=2018-07-01&map=pres'
        )
        nav.get_by_role('link', name='Show Mexico on map').click()
        expect(page.locator('#map-selection')).to_contain_text('Highlighted: Mexico')
        assert parse_qs(urlsplit(page.url).query)['election'] == ['2018-07-01']
        page.get_by_role('link', name='Open Mexico profile').first.click()
        expect(pres).to_have_value('2018-07-01')
        expect(page.locator('.ct-result:not([hidden])')).to_contain_text('López Obrador')

        leg = page.locator('[data-country-control=leg]')
        key = leg.locator('option').last.get_attribute('value')
        leg.select_option(key)
        nav.get_by_role('link', name='Show Mexico on map').click()
        expect(page.locator('.district-profile-return')).to_be_attached()
        state = parse_qs(urlsplit(page.url).query)
        assert state['view'] == ['leg'] and state['election'] == [key]
        page.locator('.district-profile-return').click()
        expect(leg).to_have_value(key)
        assert '/countries/mex?' in page.url
        assert not errors, errors
        page.close()

    browser.close()
print('Country views verified in all 23 profiles and in presidential and legislative round trips at three widths.')
