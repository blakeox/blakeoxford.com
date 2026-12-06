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
        assert nav.locator('li').count() == 4
        assert [s.split()[0] for s in nav.locator('li').all_text_contents()] == [
            'Results', 'Timeline', 'Congress', 'Compare',
        ]
        expect(nav.locator('[aria-current=page]')).to_have_text('Results')
        for view in ('timeline', 'congress'):
            path = nav.locator(f'[data-country-view={view}]').get_attribute('href')
            assert page.request.get(base + path).ok
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), country
    page.close()

    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844})
        errors = []
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.goto(base + '/countries/mex')
        nav = page.get_by_role('navigation', name='Mexico election views')
        expect(nav.locator('.ct-view-unavailable')).to_contain_text('Not available')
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
