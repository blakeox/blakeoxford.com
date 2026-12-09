"""Panama national, circuit and comparison journeys on desktop and mobile."""
import os
import sys
from playwright.sync_api import sync_playwright

base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), headless=True)
    for width in (320, 390, 768, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, java_script_enabled=False)
        page.goto(base + '/countries/pan/presidential-2024', wait_until='networkidle')
        group = page.locator('#area-11'); group.locator('summary').first.focus(); page.keyboard.press('Enter')
        assert group.evaluate('(e) => e.open')
        circuit = group.locator('details').nth(1); circuit.locator('summary').focus(); page.keyboard.press('Enter')
        assert circuit.evaluate('(e) => e.open') and circuit.get_by_text('6,266').is_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert all(t.evaluate('(e) => e.scrollWidth <= e.clientWidth') for t in group.locator('table').all())
        if width in (320, 390):
            for path in ('/countries/pan', '/countries/hti', '/countries/chl', '/countries/nic'):
                page.goto(base + path, wait_until='networkidle')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert all(a.bounding_box()['width'] >= 80 for a in page.locator('.ct-views li a').all())
        page.close()
    page = browser.new_page(viewport={'width': 390, 'height': 844})
    page.goto(base + '/compare-countries?first=PAN', wait_until='networkidle')
    assert page.locator('#cc-first').input_value() == 'PAN'
    page.get_by_role('link', name='2024 presidential votes by area and circuit').click()
    page.get_by_role('heading', name='2024 presidential votes by area').wait_for(state='visible')
    page.screenshot(path='/tmp/atlas-panama-390.png', full_page=True)
    browser.close()
print('Panama area and circuit navigation, keyboard and responsive no-JavaScript checks passed')
