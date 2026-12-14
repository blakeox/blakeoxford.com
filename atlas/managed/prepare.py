"""Assemble only the curated public Atlas outputs for Cloudflare's native bundler."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
from navigation import header, PORTFOLIO_FOOTER
from recent import content as election_index
from home import content as atlas_home
from countries import COUNTRY_VIEW_ASSETS, build_country_pages, country_map_defaults, country_views, map_country_list
from countries.salvador import build_salvador_municipal
from countries.guyana import build_guyana_regional
from countries.belize import build_belize
from countries.paraguay import build_paraguay
from comparison.build import build_comparison
from comparison.regional import build_regional_comparisons
from comparison.cross_country import build_cross_country
from world import build_world
from discovery import write_discovery
from asset_headers import write_asset_headers
from comparison.chamber_fallback import build_chamber_fallbacks
from subnational.uruguay import build_uruguay_departments
from subnational.santa_fe import build_santa_fe
from subnational.mexico_state_2027 import build_mexico_state_2027
from history import build_brazil_history, build_chile_history, build_history
from history.timelines import build_timelines
from iberia.pages import build_iberia
from coverage_matrix import build_coverage
from upcoming import build_upcoming
from subnational.nicaragua import build_nicaragua_councils
from subnational.participation import build_cuba_municipal
from official import apply_official_legislative, apply_official_presidential
from governors import build_governors
from peru_governors import build_peru_governors
from chile_runoffs import build_chile_runoffs
from chile_first_rounds import build_chile_first_rounds
from presidential_results import build_presidential
from brazil_2026 import build_brazil_2026
from brazil_2026_states import build_brazil_2026_states
from brazil_senate_2026 import build_brazil_senate
from brazil_chamber_2026 import build_brazil_chamber
from brazil_assemblies_2026 import build_brazil_assemblies
from timor_presidential import build_tl_presidential
from bolivia_runoff import build_bolivia_runoff
from peru_2026 import build_peru_2026
from costa_rica_2026 import build_costa_rica_2026
from costa_rica_2022 import build_costa_rica_2022
from haiti_departments import build_haiti_departments
from guatemala_departments import build_guatemala_departments
from panama_presidential import build_panama
from chile_governors import build_chile_governors

here = Path(__file__).resolve().parent
root = here.parent
base = root / 'styled'
overlay = root / 'latam-ui/output'
target = here / 'public.next'
HTMLS = {'regional.html', 'index.html', 'local.html', 'context.html', 'south-america.html'}
OVERLAYS = HTMLS | {'regional-geography.json', 'regional-context.json', 'regional.js', 'regional.css'}

def public_path(f):
    rel = f.relative_to(base)
    if any(x.startswith('.') for x in rel.parts):
        return False
    if len(rel.parts) == 1:
        return f.suffix in {'.html', '.css', '.js', '.json', '.csv'}
    if len(rel.parts) == 2 and rel.parts[0] == 'local':
        return bool(re.fullmatch(r'(?:index|[1-9]|1[0-9]|2[0-4])\.json', f.name))
    return len(rel.parts) == 2 and rel.parts[0] == 'brand' and f.suffix in {'.woff2', '.avif', '.svg', '.txt'}

NAV_ASSETS = '<link rel="stylesheet" href="/atlas-menu-v5.css"><script defer src="/atlas-menu-v3.js"></script>'
PAGES = {'regional.html': '/regional', 'index.html': '/argentina', 'local.html': '/local', 'context.html': '/context', 'south-america.html': '/south-america'}

def page_shell(title, description, route, body, assets=''):
    from html import escape
    head = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{escape(description, quote=True)}"><title>{escape(title)}</title><link rel="icon" href="/brand/favicon.svg"><script src="/atlas-theme-v1.js"></script><link rel="stylesheet" href="/atlas.css"><link rel="stylesheet" href="/atlas-design-v1.css">'
    footer = f'</main><div class="bo-site-footer">{PORTFOLIO_FOOTER}</div></body></html>'
    return head + NAV_ASSETS + assets + '</head><body>' + header(route) + '<main id="main-content" tabindex="-1">' + body + footer

def homepage():
    db = json.loads((target / 'regional-votes.json').read_text())
    geo = json.loads((overlay / 'regional-geography.json').read_text())
    return page_shell(
        'Latin America Election Atlas · Elections and voting history',
        'Explore elections, voting history, and political geography across Latin America, with regional maps, recent results, and country profiles.',
        '/', atlas_home(db, geo), '<script src="/atlas-home-compat-v1.js"></script><link rel="stylesheet" href="/atlas-home-v2.css">')

def recent_page():
    head = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Explore presidential and lower-house elections recorded across Latin America since 2020."><title>Recent elections · Latin America Election Atlas</title><link rel="icon" href="/brand/favicon.svg"><script src="/atlas-theme-v1.js"></script><link rel="stylesheet" href="/atlas.css"><link rel="stylesheet" href="/atlas-design-v1.css"><link rel="stylesheet" href="/recent-v2.css"><script defer src="/recent-v2.js"></script>'
    footer = f'</main><div class="bo-site-footer">{PORTFOLIO_FOOTER}</div></body></html>'
    return head + NAV_ASSETS + '</head><body>' + header('/elections') + '<main id="main-content" tabindex="-1">' + election_index(json.loads((target / 'regional-votes.json').read_text())) + footer

def docs():
    head = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Connect your AI to the Election Atlas’s public election and context data with MCP."><title>Connect AI · Latin America Election Atlas</title><link rel="icon" href="/brand/favicon.svg"><script src="/atlas-theme-v1.js"></script><link rel="stylesheet" href="/atlas.css"><link rel="stylesheet" href="/atlas-design-v1.css">'
    footer = f'</main><div class="bo-site-footer">{PORTFOLIO_FOOTER}</div></body></html>'
    return head + NAV_ASSETS + '</head><body>' + header('/connect') + '<main id="main-content" tabindex="-1">' + (root / 'mcp/connect-content.html').read_text() + footer

ARGENTINA_TOOLS = {
    '/argentina': '2023 province map',
    '/local': '2023 voting circuits',
    '/context': 'Argentina data overlays',
}

def argentina_breadcrumb(route):
    if route not in ARGENTINA_TOOLS:
        return ''
    return f'<nav class="atlas-argentina-breadcrumb" aria-label="Breadcrumb"><a href="/countries">All countries</a><span aria-hidden="true">›</span><a href="/countries/arg">Argentina profile</a><span aria-hidden="true">›</span><span aria-current="page">{ARGENTINA_TOOLS[route]}</span></nav>'


if target.exists():
    shutil.rmtree(target)
target.mkdir()
votes_file = target / 'regional-votes.json'
subprocess.run([sys.executable, str(root / 'latam-ui/build.py'), '--votes-only', str(votes_file)], check=True)
initial_votes = json.loads(votes_file.read_text())
for source in sorted(base.rglob('*')):
    if not source.is_file() or source.is_symlink() or not public_path(source):
        continue
    rel = source.relative_to(base).as_posix()
    if rel == 'regional-votes.json':
        continue  # Generated from the disjoint sources above, not copied.
    input_file = overlay / rel if rel in OVERLAYS else source
    if rel == 'regional.html':
        input_file = root / 'latam-ui/explorer' / rel
    path = target / ('argentina.html' if rel == 'index.html' else rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    if rel in HTMLS:
        html, n = re.subn(r'(<body>).*?(<main id="main-content"[^>]*>)', lambda match: match[1] + header(PAGES[rel]) + match[2] + argentina_breadcrumb(PAGES[rel]), input_file.read_text(), count=1, flags=re.S)
        if n != 1:
            raise RuntimeError(f'Missing Atlas page shell in {rel}')
        html = html.replace('</head>', NAV_ASSETS + '</head>', 1)
        html = re.sub(r'(<div class="bo-site-footer">).*?(</div>)', lambda match: match[1] + PORTFOLIO_FOOTER + match[2], html, count=1, flags=re.S)
        path.write_text(html)
        if rel == 'regional.html':
            picker = '<!-- country-picker -->'
            if picker not in html:
                raise RuntimeError('Missing regional country picker slot')
            html = html.replace(picker, map_country_list(initial_votes), 1)
            path.write_text(html)
            (target / 'connect.html').write_text(docs())
    else:
        shutil.copyfile(input_file, path)
votes = apply_official_presidential(initial_votes, root / 'latam-data/official')
votes = apply_official_legislative(votes, root / "latam-data/official",
                                  json.loads((target / "regional-geography.json").read_text()))
votes_file.write_text(json.dumps(votes, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n')
(target / 'index.html').write_text(homepage())
(target / 'elections.html').write_text(recent_page())
build_country_pages(target, target, page_shell)
build_nicaragua_councils(target, page_shell, country_views, COUNTRY_VIEW_ASSETS)
shutil.copy2(here / 'subnational' / 'nicaragua-councils-v1.css', target)
build_uruguay_departments(target, page_shell, country_views, COUNTRY_VIEW_ASSETS)
shutil.copy2(Path(__file__).parent / 'subnational' / 'uruguay-departments-v1.css', target)

comparison_votes = votes


def comparison_country_views(code, name, active):
    return country_views(code, name, active, **country_map_defaults(comparison_votes[code]))


build_salvador_municipal(target, page_shell, comparison_country_views("SLV", "El Salvador", "municipal"), COUNTRY_VIEW_ASSETS)
build_guyana_regional(target, page_shell, comparison_country_views("GUY", "Guyana", "regional-councils"), COUNTRY_VIEW_ASSETS)
build_belize(target, page_shell, comparison_country_views("BLZ", "Belize", "municipal"), COUNTRY_VIEW_ASSETS)
build_paraguay(target, page_shell, comparison_country_views("PRY", "Paraguay", "departments"), COUNTRY_VIEW_ASSETS)
build_comparison(target, target, page_shell)
chamber_peers = build_chamber_fallbacks(target, page_shell, comparison_country_views, COUNTRY_VIEW_ASSETS)
build_regional_comparisons(target, target, page_shell, comparison_country_views, COUNTRY_VIEW_ASSETS, chamber_peers=chamber_peers)
build_history(target, page_shell)
build_chile_history(target, page_shell)
build_brazil_history(target, page_shell)
build_timelines(target, target, page_shell)
build_iberia(target, page_shell)
build_world(target, page_shell)
(target / '404.html').write_text(page_shell(
    'Page not found · Election Atlas', 'Find a working route in the Election Atlas.', '/404',
    '<header><p class="eyebrow">Error 404</p><h1>Page not found</h1>'
    '<p class="sub">This Atlas page may have moved or the address may be incomplete.</p></header>'
    '<section class="panel" aria-label="Explore the Atlas"><ul><li><a href="/">Atlas home</a></li>'
    '<li><a href="/regional">Regional map</a></li><li><a href="/countries">Country profiles</a></li>'
    '<li><a href="/world">World profiles</a></li></ul></section>'), encoding='utf-8')
build_upcoming(target, page_shell)
build_mexico_state_2027(target, page_shell, comparison_country_views("MEX", "Mexico", "state-contests-2027"), COUNTRY_VIEW_ASSETS)
build_cuba_municipal(target, page_shell, country_views("CUB", "Cuba", "local", map_view=None), COUNTRY_VIEW_ASSETS)
build_governors(target, page_shell, lambda code, name, active: country_views(code, name, active, map_view=None), COUNTRY_VIEW_ASSETS)
build_santa_fe(target, page_shell, country_views("ARG", "Argentina", "santa-fe-governors", map_view=None), COUNTRY_VIEW_ASSETS)
build_chile_governors(target, page_shell, country_views("CHL", "Chile", "regional-governors", map_view=None), COUNTRY_VIEW_ASSETS)
build_peru_governors(target, page_shell, country_views("PER", "Peru", "regional-governors", map_view=None), COUNTRY_VIEW_ASSETS)
build_chile_runoffs(target, page_shell, country_views("CHL", "Chile", "runoffs", map_view=None), COUNTRY_VIEW_ASSETS)
build_chile_first_rounds(target, page_shell, country_views("CHL", "Chile", "first-rounds", map_view=None), COUNTRY_VIEW_ASSETS)
build_presidential(target, page_shell)
build_brazil_2026(target, page_shell, country_views("BRA", "Brazil", "presidential-2026", map_view=None), COUNTRY_VIEW_ASSETS)
build_brazil_2026_states(target, page_shell, country_views("BRA", "Brazil", "presidential-2026-states", map_view=None), COUNTRY_VIEW_ASSETS)
build_brazil_senate(target, page_shell, country_views("BRA", "Brazil", "senate-2026", map_view=None), COUNTRY_VIEW_ASSETS)
build_brazil_chamber(target, page_shell, country_views("BRA", "Brazil", "chamber-2026", map_view=None), COUNTRY_VIEW_ASSETS)
build_brazil_assemblies(target, page_shell, country_views("BRA", "Brazil", "assemblies-2026", map_view=None), COUNTRY_VIEW_ASSETS)
build_tl_presidential(target, page_shell)
build_haiti_departments(target, page_shell, country_views("HTI", "Haiti", "departments", map_view=None), COUNTRY_VIEW_ASSETS)
build_guatemala_departments(target, page_shell, country_views("GTM", "Guatemala", "departments", map_view=None), COUNTRY_VIEW_ASSETS)
build_panama(target, page_shell, country_views("PAN", "Panama", "presidential-2024", map_view=None), COUNTRY_VIEW_ASSETS)
build_bolivia_runoff(target, page_shell, country_views("BOL", "Bolivia", "runoff-2025", map_view=None), COUNTRY_VIEW_ASSETS)
build_peru_2026(target, page_shell, country_views("PER", "Peru", "presidential-2026", map_view=None), COUNTRY_VIEW_ASSETS)
build_costa_rica_2026(target, page_shell, country_views("CRI", "Costa Rica", "presidential-2026", map_view=None), COUNTRY_VIEW_ASSETS)
build_costa_rica_2022(target, page_shell, country_views("CRI", "Costa Rica", "presidential-2022", map_view=None), COUNTRY_VIEW_ASSETS)
build_coverage(target, target, page_shell)
build_cross_country(target, page_shell)
shutil.copyfile(here / "governors-v1.css", target / "governors-v1.css")
for suffix in ('css', 'js'):
    shutil.copyfile(root / 'latam-ui/explorer' / f'regional.{suffix}', target / f'regional-explorer-v2.{suffix}')
    shutil.copyfile(root / 'latam-ui/explorer/legacy' / f'regional.{suffix}', target / f'regional-explorer-v1.{suffix}')
shutil.copyfile(root / 'latam-ui/explorer' / 'regional.js', target / 'regional-explorer-v3.js')
shutil.copyfile(root / 'latam-ui/explorer/legacy' / 'regional-v2.js', target / 'regional-explorer-v2.js')
for asset in ('atlas-menu-v2.css', 'atlas-menu-v2.js', 'atlas-menu-v3.css', 'atlas-menu-v3.js', 'atlas-menu-v4.css', 'atlas-menu-v5.css', 'recent-v1.css', 'recent-v1.js', 'recent-v2.css', 'recent-v2.js', 'atlas-home-v1.css', 'atlas-home-v2.css', 'atlas-home-compat-v1.js', 'compare-v1.css', 'compare-v1.js', 'history-v1.css', 'timeline-filter-v1.js', 'upcoming-v1.css', 'upcoming-v1.js'):
    shutil.copyfile(here / asset, target / asset)
shutil.copyfile(here / 'social-card.jpg', target / 'social-card.jpg')
write_discovery(target)
write_asset_headers(target)
if (here / 'public').exists():
    shutil.rmtree(here / 'public')
target.rename(here / 'public')
print(f'Assembled {sum(f.is_file() for f in (here / "public").rglob("*"))} public Atlas files')
