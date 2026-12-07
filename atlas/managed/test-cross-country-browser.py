"""Exercise comparison selection, shared URLs, reflow, and the no-JS fallback."""
import os
import sys
from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (320, 390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844})
        page.goto(base + '/compare-countries')
        total = page.locator('.cc-card[data-country]').count()
        assert total >= 31
        page.get_by_label('First country').select_option('MEX')
        page.get_by_label('Second country').select_option('ESP')
        expect(page.locator('#cc-status')).to_have_text('Showing 2 countries.')
        expect(page.locator('.cc-card:visible')).to_have_count(2)
        assert page.locator('.cc-card:visible').evaluate_all('(cards) => cards.map(card => card.dataset.country)') == ['MEX', 'ESP']
        expect(page.locator('.cc-card[data-country="MEX"] .cc-legislature')).to_contain_text('Chamber of Deputies')
        expect(page.locator('.cc-card[data-country="ESP"] .cc-legislature')).to_contain_text('awaiting certification')
        assert 'first=MEX' in page.url and 'second=ESP' in page.url
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        page.reload()
        expect(page.get_by_label('First country')).to_have_value('MEX')
        expect(page.get_by_label('Second country')).to_have_value('ESP')
        assert page.locator('.cc-card:visible').evaluate_all('(cards) => cards.map(card => card.dataset.country)') == ['MEX', 'ESP']
        page.get_by_label('Second country').select_option('MEX')
        expect(page.locator('#cc-status')).to_have_text('Both selections are the same. Choose a different second country to compare.')
        expect(page.locator('.cc-card:visible')).to_have_count(1)
        page.reload()
        expect(page.locator('#cc-status')).to_have_text('Both selections are the same. Choose a different second country to compare.')
        page.get_by_label('Second country').select_option('ESP')
        page.get_by_label('First country').select_option('BRA')
        brazil = page.locator('.cc-card[data-country="BRA"]')
        expect(brazil).to_contain_text('118,229,719')
        expect(brazil).to_contain_text('Brazil TSE')
        expect(brazil).to_contain_text('omits Léo Péricles')
        page.get_by_label('First country').select_option('URY')
        uruguay = page.locator('.cc-card[data-country="URY"]')
        expect(uruguay).to_contain_text('2,324,147')
        expect(uruguay).to_contain_text('referendum-only ballots are excluded')
        page.get_by_label('First country').select_option('ARG')
        argentina = page.locator('.cc-card[data-country="ARG"] .cc-legislature')
        expect(argentina).to_contain_text('64 of 127 seats contested (257 seats in full chamber)')
        expect(argentina).to_contain_text('provisional')
        page.get_by_label('First country').select_option('AGO')
        expect(page.locator('.cc-card[data-country="AGO"] .cc-legislature')).to_contain_text('124 of 220 seats contested')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        if page.locator('#cc-first option[value="GNQ"]').count():
            page.get_by_label('First country').select_option('GNQ')
            page.get_by_label('Second country').select_option('STP')
            gnq = page.locator('.cc-card[data-country="GNQ"]')
            expect(gnq).to_contain_text('97.00%')
            expect(gnq.locator('.cc-legislature')).to_contain_text('100 of 100 seats contested')
            expect(page.locator('.cc-card[data-country="STP"] .cc-legislature')).to_contain_text('Reported seat allocation')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
        page.get_by_role('button', name='Show all countries').click()
        expect(page.locator('.cc-card:visible')).to_have_count(total)
        page.close()
    page = browser.new_page(java_script_enabled=False, viewport={'width': 390, 'height': 844})
    page.goto(base + '/compare-countries')
    expect(page.locator('#cc-filter')).to_be_hidden()
    expect(page.locator('.cc-card:visible')).to_have_count(total)
    expect(page.locator('.cc-card[data-country="AGO"] .cc-legislature')).to_contain_text('124 of 220 seats contested')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
    browser.close()
print('Cross-country selection, shared links, reflow and no-JS fallback passed.')
