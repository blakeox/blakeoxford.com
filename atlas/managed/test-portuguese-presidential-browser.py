import os
import sys
from playwright.sync_api import sync_playwright
base=sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8278'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_BIN'),headless=True)
 for width in (320,390,768,1280):
  page=b.new_page(viewport={'width':width,'height':844},java_script_enabled=False)
  for path in ('/world/cpv/presidential','/iberia/prt/presidential'):
   page.goto(base+path,wait_until='networkidle')
   assert page.locator('h1').is_visible()
   if 'cpv' in path:
    detail=page.locator('#constituency-6'); detail.locator('summary').focus(); page.keyboard.press('Enter'); assert detail.evaluate('(e)=>e.open'); assert detail.get_by_text('1,055').is_visible()
   assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width,path,'document')
   assert all(page.locator('table').nth(i).evaluate('(e)=>e.scrollWidth <= e.clientWidth') for i in range(page.locator('table').count())), (width,path,'table')
  page.close()
 page=b.new_page(viewport={'width':390,'height':844});page.goto(base+'/compare-countries',wait_until='networkidle');page.select_option('#cc-first','CPV');page.select_option('#cc-second','PRT');assert page.get_by_role('link',name='Explore presidential results').count()==2;assert page.locator('#cc-matrix').is_visible();page.screenshot(path='/tmp/atlas-portuguese-compare-390.png',full_page=True);page.close();b.close()
print('Cabo Verde and Portugal responsive, keyboard, no-JavaScript and cross-country journeys passed')
