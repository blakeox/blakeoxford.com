"""Verify Angola navigation, source context and accessible table on small screens."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844})
        page.goto(base + '/compare-countries?first=AGO')
        expect(page.locator('.cc-card:visible')).to_have_count(1)
        page.get_by_role('link', name='Explore Angola’s 2022 result').click()
        expect(page.locator('h1')).to_have_text('Angola')
        expect(page.get_by_role('region', name='Angola national party results')).to_be_visible()
        expect(page.get_by_text("commission's 0.42%", exact=False)).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        table = page.get_by_role('region', name='Angola national party results')
        table.focus()
        expect(table).to_be_focused()
        page.goto(base + '/compare-countries?first=CPV')
        expect(page.locator('.cc-card:visible')).to_have_count(1)
        page.get_by_role('link', name='Explore Cabo Verde’s constituency seats').click()
        expect(page.locator('h1')).to_have_text('Cabo Verde')
        districts = page.get_by_role('region', name='Cabo Verde constituency seat allocations')
        expect(districts.locator('tbody tr')).to_have_count(13)
        districts.focus()
        expect(districts).to_be_focused()
        page.locator('#local-votes summary', has_text='Santiago Sul').click()
        votes = page.get_by_role('region', name='Santiago Sul party votes')
        expect(votes).to_contain_text('26,178')
        votes.focus()
        expect(votes).to_be_focused()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        page.close()
    browser.close()
print('Angola comparison link, published-share context, table focus, and mobile reflow passed.')
