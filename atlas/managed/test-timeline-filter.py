"""Verify timeline filters and their no-JavaScript fallback in Chromium."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8822'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844})
        page.goto(base + '/timelines/arg')
        category = page.get_by_label('Show records')
        all_count = page.locator('[data-group]').count()
        context_count = page.locator('[data-group="context"]').count()
        expect(page.locator('.hist-method').first).to_contain_text(f'{all_count - context_count} election entries')
        expect(page.locator('.hist-method').first).to_contain_text(f'{context_count} historical context entries')
        expect(page.get_by_role('status')).to_have_text(f'Showing {all_count} of {all_count} records.')
        for group in ('presidential', 'congressional', 'context'):
            category.select_option(group)
            count = page.locator(f'[data-group="{group}"]').count()
            assert 0 < count < all_count
            expect(page.get_by_role('status')).to_have_text(f'Showing {count} of {all_count} records.')
            expect(page.locator(f'[data-group]:not([data-group="{group}"]):visible')).to_have_count(0)
            assert page.locator('[data-decade]:visible').count() == page.locator('[data-decade-link]:visible').count()
            link = page.locator('[data-decade-link]:visible').first
            target = link.get_attribute('href')
            link.click()
            expect(page.locator(target + ' h2')).to_be_in_viewport()
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        category.select_option('all')
        expect(page.locator('[data-group]:visible')).to_have_count(all_count)
        page.goto(base + '/timelines/blz')
        expect(page.get_by_role('option', name='Presidential', exact=False)).to_have_count(0)
        expect(page.get_by_role('option', name='Congressional', exact=False)).to_have_count(1)
        page.close()
    page = browser.new_page(java_script_enabled=False)
    page.goto(base + '/timelines/arg')
    expect(page.get_by_label('Show records')).to_be_hidden()
    expect(page.locator('[data-group]:visible')).to_have_count(page.locator('[data-group]').count())
    expect(page.get_by_role('navigation', name='Jump to decade')).to_be_visible()
    browser.close()
print('Timeline filters passed at 320, 390 and 1280 px, including no-JavaScript fallback.')
