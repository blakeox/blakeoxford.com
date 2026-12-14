"""Verify first-load payloads and lazy navigation in a real browser."""

import os
import sys
from urllib.parse import urlsplit
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8799'


def track(page):
    requests = []
    page.on('request', lambda result: requests.append(urlsplit(result.url).path))
    return requests


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 390, 'height': 850})
    paths = track(page)
    page.goto(base + '/regional')
    summary = page.locator('#summary')
    expect(summary).to_contain_text('have presidential returns')
    assert paths.count('/global-map-pres.json') == 1, paths
    assert not any(path in paths for path in ['/regional-votes.json', '/global-map-leg.json', '/global-map-blocs.json'])
    mode = page.locator('#map-mode')
    page.locator('#map-refine').evaluate("(el) => { el.open = true; }")
    mode.select_option('leg')
    expect(summary).to_contain_text('have lower-house constituency returns')
    assert paths.count('/global-map-leg.json') == 1, paths
    mode.select_option('pres')
    expect(summary).to_contain_text('have presidential returns')
    assert paths.count('/global-map-pres.json') == 1, paths
    page.go_back()
    expect(summary).to_contain_text('have lower-house constituency returns')
    assert paths.count('/global-map-leg.json') == 1, paths
    page.close()

    page = browser.new_page()
    paths = track(page)
    page.goto(base + '/regional?country=CRI&view=leg&election=926001#districts')
    expect(page.locator('#districts')).to_be_visible()
    expect(page.locator('#districts')).to_contain_text('Constituency strongholds')
    assert '/global-map-leg.json' in paths and '/global-map-pres.json' not in paths, paths
    assert '/regional-votes.json' not in paths
    page.close()

    page = browser.new_page()
    page.route('**/global-map-leg.json', lambda route: route.fulfill(status=503), times=1)
    page.goto(base + '/regional')
    summary = page.locator('#summary')
    expect(summary).to_contain_text('have presidential returns')
    page.locator('#map-mode').select_option('leg')
    expect(summary).to_contain_text('Select it again to retry')
    expect(page.locator('#map-mode')).to_have_value('pres')
    page.locator('#map-mode').select_option('leg')
    expect(summary).to_contain_text('have lower-house constituency returns')
    browser.close()
print('Regional payloads loaded on demand, cached in session, and deep links retained election detail.')
