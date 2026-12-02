"""Exercise Mexico entity deep links and repeat jumps at desktop and phone widths."""
import os
import sys

from playwright.sync_api import expect, sync_playwright

base = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:8797'
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'), args=['--no-sandbox'])
    for width in (390, 1280):
        page = browser.new_page(viewport={'width': width, 'height': 844}, has_touch=width < 500)
        page.goto(base + '/compare/mex')
        choice = page.get_by_label('Federal entity', exact=True)
        jump = page.get_by_role('link', name='View entity results')
        choice.select_option('12')
        jump.click()
        heading = page.locator('#district-12 h2')
        expect(heading).to_be_focused()
        expect(heading).to_be_in_viewport()
        original = page.url
        original_history = page.evaluate('history.length')
        assert original.endswith('#district-12'), original

        # The link is back near the top, but the URL still points at the result.
        page.evaluate('window.scrollTo(0, 0)')
        expect(heading).not_to_be_in_viewport()
        page.evaluate('''() => {
            const originalScroll = Element.prototype.scrollIntoView;
            window.resultJumpCount = 0;
            Element.prototype.scrollIntoView = function (...args) {
                if (this === document.querySelector('#district-12 h2')) window.resultJumpCount++;
                return originalScroll.apply(this, args);
            };
        }''')
        jump.focus()
        jump.press('Enter')
        expect(heading).to_be_focused()
        expect(heading).to_be_in_viewport()
        assert page.evaluate('window.resultJumpCount') == 1, 'Repeat jumps must scroll explicitly'
        assert page.url == original
        assert page.evaluate('history.length') == original_history

        page.reload()
        expect(choice).to_have_value('12')
        choice.select_option('13')
        jump.click()
        expect(page.locator('#district-13 h2')).to_be_in_viewport()
        page.go_back()
        expect(choice).to_have_value('12')
        page.close()
    page = browser.new_page(java_script_enabled=False)
    page.goto(base + '/compare/mex')
    expect(page.locator('.cmp-district')).to_have_count(32)
    page.locator('.cmp-table').get_by_role('link', name='Guerrero', exact=True).first.click()
    assert page.url.endswith('#district-12'), page.url
    browser.close()
print('Mexico comparison passed repeat same-hash jumps, focus, history and no-JavaScript links.')
