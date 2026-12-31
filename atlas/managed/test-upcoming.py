"""Exercise source data and responsive calendar UX with a controlled client date."""
from datetime import datetime, timezone
import os
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

PROVINCIAL_SCHEDULES = (
    ('arg-neuquen-general-2027', '2027-02-14', '1860/2026'),
    ('arg-chubut-general-2027', '2027-03-21', '1872/2026'),
    ('arg-tucuman-general-2027', '2027-05-09', '11/2026'),
    ('arg-salta-general-2027', '2027-05-16', '762/2026'),
)

base = sys.argv[1]
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1051, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 850}, timezone_id='UTC')
        page.clock.set_fixed_time(datetime(2026, 12, 1, 12, tzinfo=timezone.utc))
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        assert page.goto(base + '/upcoming').ok
        payload = page.request.get(base + '/upcoming.json').json()
        rows = payload['events']
        assert len(rows) == len({r['id'] for r in rows})
        costa_rica = next(r for r in rows if r['id'] == 'cri-municipal')
        assert (costa_rica['date'], costa_rica['confidence']) == ('2028-02-06', 'announced')
        belize = next(r for r in rows if r['id'] == 'blz-municipal')
        assert (belize['date'], belize['confidence']) == ('2027-03-03', 'announced')
        by_id = {r['id']: r for r in rows}
        for event_id, date in (
            ('arg-santa-fe-paso-2027', '2027-04-18'),
            ('arg-santa-fe-general-2027', '2027-06-13'),
        ):
            row = by_id[event_id]
            assert (row['country_code'], row['profile'], row['date'], row['precision'], row['confidence']) == (
                'ARG', '/countries/arg', date, 'day', 'scheduled')
            assert '2759/2026' in row['authority']
            expect(page.locator(f'#{event_id} time')).to_have_attribute('datetime', date)
        for event_id, date, decree in PROVINCIAL_SCHEDULES:
            row = by_id[event_id]
            assert (row['country_code'], row['profile'], row['date'], row['precision'], row['confidence']) == (
                'ARG', '/countries/arg', date, 'day', 'scheduled')
            assert decree in row['authority']
            expect(page.locator(f'#{event_id} time')).to_have_attribute('datetime', date)
        assert (by_id['arg-general']['date'], by_id['arg-general']['confidence']) == ('2027-10-24', 'statutory')
        future = [r for r in rows if (r['through'] or r['date']) >= '2026-12-01']
        central = [r for r in future if r['region'] == 'Central America']
        assert all(urlsplit(r['source_url']).scheme == 'https' for r in rows)
        assert all(page.request.get(base + r['profile']).ok for r in rows)
        assert next(r for r in rows if r['id'] == 'prt-azores')['date'] == '2028-09'
        midoes = by_id['prt-midoes-parish-2027']
        assert (midoes['country_code'], midoes['profile'], midoes['date'], midoes['precision'], midoes['confidence']) == (
            'PRT', '/iberia/prt', '2027-02-28', 'day', 'scheduled')
        assert midoes['source_url'] == 'https://www.cne.pt/content/af-de-midoes-tabuacoimbra'
        assert '15408/2026' in midoes['authority']
        assert (by_id['prt-parish']['date'], by_id['prt-parish']['confidence']) == ('2027-01-10', 'scheduled')
        assert by_id['slv-general']['date'] == midoes['date']
        expect(page.locator('#prt-midoes-parish-2027 time')).to_have_attribute('datetime', '2027-02-28')
        expect(page.locator('#prt-midoes-parish-2027')).to_contain_text('Not a national or general local election.')
        assert {r['country']: r['region'] for r in rows}.items() >= {
            'Peru': 'South America', 'El Salvador': 'Central America', 'Costa Rica': 'Central America', 'Belize': 'Central America',
            'Mexico': 'Mexico', 'Guatemala': 'Central America', 'Haiti': 'Selected Caribbean',
            'Argentina': 'South America', 'Colombia': 'South America',
            'Spain': 'Iberian peers', 'Portugal': 'Iberian peers',
        }.items()
        expect(page.get_by_role('option', name='Mexico', exact=True)).to_have_count(1)
        expect(page.get_by_role('option', name='Selected Caribbean', exact=True)).to_have_count(1)
        expect(page.locator('[data-next-vote]')).to_have_attribute('href', '#per-regional-runoffs')
        expect(page.get_by_role('status')).to_have_text(f'{len(future)} of {len(future)} future dates')
        page.get_by_label('Region', exact=True).select_option('Central America')
        expect(page.get_by_role('status')).to_have_text(f'{len(central)} of {len(future)} future dates')
        page.get_by_label('Date confidence', exact=True).select_option('preliminary')
        expect(page.get_by_role('status')).to_have_text(f"{sum(r['confidence'] == 'preliminary' for r in central)} of {len(future)} future dates")
        page.get_by_label('Year', exact=True).select_option('2028')
        expect(page.get_by_text('No elections match these filters.')).to_be_visible()
        page.get_by_role('button', name='Reset').click()
        expect(page.get_by_role('status')).to_have_text(f'{len(future)} of {len(future)} future dates')
        page.evaluate("location.hash = 'esp-parliament'")
        expect(page.locator('#esp-parliament')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        assert not errors, errors
        page.close()
    page = browser.new_page(java_script_enabled=False, viewport={'width': 390,'height': 850})
    assert page.goto(base + '/upcoming').ok
    expect(page.get_by_role('heading', name='Upcoming elections')).to_be_visible()
    expect(page.locator('.up-filter')).to_be_hidden()
    expect(page.locator('#mex-legislative-local')).to_be_visible()
    expect(page.locator('#cri-municipal')).to_contain_text('Authority-announced date')
    expect(page.locator('#blz-municipal')).to_contain_text('Authority-announced date')
    expect(page.locator('#esp-local')).to_contain_text('Statutory estimate')
    expect(page.locator('#prt-midoes-parish-2027 time')).to_have_attribute('datetime', '2027-02-28')
    expect(page.locator('#prt-midoes-parish-2027')).to_contain_text('Official schedule')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    for event_id, date, _ in PROVINCIAL_SCHEDULES:
        expect(page.locator(f'#{event_id} time')).to_have_attribute('datetime', date)
        expect(page.locator(f'#{event_id}')).to_contain_text('Official schedule')
    browser.close()
print('Upcoming calendar data, navigation, filters, mobile and no-JS passed.')
