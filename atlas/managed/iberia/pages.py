"""Static comparison profiles outside the Latin America election dataset."""
from datetime import date
from html import escape
import json
from pathlib import Path
from shutil import copyfile
from urllib.parse import urlsplit

from .comparison import build_comparison
from .portugal import build_portugal
from .spain import build_spain

HERE = Path(__file__).parent
ASSETS = '<link rel="stylesheet" href="/iberia-v1.css">'
MONTHS = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()
STATUS = {
    'certified': 'Certified results',
    'historical_results': 'Historical results',
    'pending_certification': 'Definitive results pending',
}


def source_html(source):
    url = urlsplit(source['url'])
    if url.scheme != 'https' or not url.netloc:
        raise ValueError('Invalid Iberian source URL')
    return f'<a href="{escape(source["url"], quote=True)}">{escape(source["label"])}</a>'


def date_html(when):
    if '–' in when:
        return escape(when)
    d = date.fromisoformat(when)
    return f'<time datetime="{d.isoformat()}">{d.day} {MONTHS[d.month - 1]} {d.year}</time>'


def election_html(item, chamber):
    when = item['date']
    total = item['total_seats']
    seats = item.get('seats', ())
    sources = source_html(item['source'])
    if item.get('grouping_source'):
        sources += ' · ' + source_html(item['grouping_source'])
    results = ''
    if seats:
        if sum(n for _, n in seats) != total or any(not isinstance(n, int) or n < 1 for _, n in seats):
            raise ValueError(f'Invalid Iberian seat allocation for {when}')
        rows = ''.join(
            f'<tr><th scope="row">{escape(label)}</th>'
            f'<td><span class="ib-bar" aria-hidden="true"><span style="--ib-share:{100 * count / total:.3f}%"></span></span>'
            f'<span>{count}</span></td></tr>'
            for label, count in seats
        )
        results = f'<details class="ib-breakdown"><summary>View seats by party or alliance</summary><table><caption>{escape(chamber)} seat allocation</caption><thead><tr><th scope="col">Party or alliance</th><th scope="col">Seats</th></tr></thead><tbody>{rows}</tbody></table></details>'
    return (f'<li class="panel ib-entry" id="vote-{when}"><p class="ib-label">{STATUS[item["status"]]}</p>'
            f'<h3>{date_html(when)}</h3><p><strong>{total} seats</strong> · Outright majority: {total // 2 + 1}</p>'
            f'<p>{escape(item["note"])}</p>{results}<p class="ib-source">{sources}</p></li>')


def history_html(item):
    return (f'<li class="panel ib-entry"><p class="ib-label">{escape(item["kind"])} · {date_html(item["date"])}</p>'
            f'<h3>{escape(item["title"])}</h3><p>{escape(item["note"])}</p>'
            f'<p class="ib-source">{source_html(item["source"])}</p></li>')


def peer_nav(slug):
    links = (
        ('/iberia', 'Iberian peers'),
        ('/iberia/esp', 'Spain'),
        ('/iberia/prt', 'Portugal'),
    )
    current = '/iberia' if not slug else f'/iberia/{slug}'
    items = []
    for path, label in links:
        selected = ' aria-current="page"' if current == path else ''
        items.append(f'<a href="{path}"{selected}>{label}</a>')
    return f'<nav class="ib-nav" aria-label="Iberian peers">{"".join(items)}</nav>'


def peer_page(slug, peer, page_shell):
    name = peer['name']
    chamber = peer['chamber']
    safename = escape(name)
    election_items = ''.join(election_html(item, chamber) for item in peer['elections'])
    history_items = ''.join(history_html(item) for item in peer['history'])
    local_link = '<a href="/iberia/prt/constituencies">Constituency results</a><a href="/iberia/prt/presidential">2026 presidential results</a>' if slug == 'prt' else '<a href="/iberia/esp/constituencies">2023 constituency seats</a>'
    local_scope = 'Portugal parliamentary constituency returns are available for 2024 and 2025; the 2026 presidential first round and runoff are available nationally.' if slug == 'prt' else 'Spain’s 2023 constituency seat allocation is available; the 2026 results remain separate.'
    body = f"""
<div class="ib-page">
{peer_nav(slug)}
<header class="ib-intro">
  <p class="eyebrow">Iberian peer · Outside Latin America totals</p>
  <h1>{safename}</h1>
  <p class="sub">Selected parliamentary results and the transition to democracy.</p>
</header>
<nav class="ib-nav" aria-label="{safename} profile sections">
  <a href="#results">Election results</a><a href="/iberia/{slug}/compare">Compare elections</a>{local_link}<a href="#chronology">Democratic transition</a><a href="#method">Sources and scope</a>
</nav>
<section id="results" aria-labelledby="ib-results">
  <h2 id="ib-results">Parliamentary elections</h2>
  <p>{escape(peer['system'])} {source_html(peer['system_source'])}.</p>
  <ol class="ib-list">{election_items}</ol>
</section>
<section id="chronology" aria-labelledby="ib-chronology">
  <h2 id="ib-chronology">Democratic transition</h2>
  <ol class="ib-list">{history_items}</ol>
</section>
<section class="panel ib-entry" id="method" aria-labelledby="ib-method">
  <h2 id="ib-method">Sources and scope</h2>
  <p>This is a selection of national legislative elections, not a complete archive. Seats show the allocation at the election, not later party switches, the governing coalition, or a direct vote for head of government.</p>
  <p>All figures stay outside Latin America maps and aggregate counts. {local_scope}</p>
  <p><a href="/iberia/{slug}.json">Download the underlying profile JSON</a></p>
</section>
</div>"""
    return page_shell(f'{name} · Iberian peers', f'Explore selected {name} parliamentary results and democratic transition.', f'/iberia/{slug}', body, ASSETS)


def build_iberia(target, page_shell):
    peers = json.loads((HERE / 'peers.json').read_text(encoding='utf-8'))
    folder = target / 'iberia'
    folder.mkdir(exist_ok=True)
    for slug, peer in peers.items():
        export = {'scope': 'iberian_peer', 'included_in_latin_america_totals': False, **peer}
        (folder / f'{slug}.html').write_text(peer_page(slug, peer, page_shell), encoding='utf-8')
        (folder / f'{slug}.json').write_text(json.dumps(export, ensure_ascii=False) + '\n', encoding='utf-8')

        build_comparison(folder, slug, peer, page_shell, source_html, date_html, peer_nav(None), ASSETS)

    build_portugal(folder, page_shell, peer_nav(None), ASSETS)
    build_spain(folder, page_shell, peer_nav(None), ASSETS)

    cards = ''.join(f'<li><a href="/iberia/{slug}"><strong>{escape(peer["name"])}</strong><span>{escape(peer["chamber"])} results and democratic transition</span></a></li>' for slug, peer in peers.items())
    body = f"""
<div class="ib-page">
{peer_nav('')}
<header class="ib-intro">
  <p class="eyebrow">Comparative politics · Iberian Peninsula</p>
  <h1>Iberian peers</h1>
  <p class="sub">Compare Spain and Portugal through parliamentary elections and their transitions from dictatorship to democracy.</p>
</header>
<section aria-labelledby="ib-countries">
  <h2 id="ib-countries">Explore the countries</h2>
  <ul class="ib-cards">{cards}</ul>
</section>
<section class="panel ib-entry" aria-labelledby="ib-context">
  <h2 id="ib-context">Why Iberia is here</h2>
  <p>Spanish and Portuguese colonial rule shaped languages and institutions in much of Spanish-speaking America and Brazil, respectively. Indigenous peoples and African-diaspora communities also shaped these societies. Their political histories cannot be read as extensions of Iberia.</p>
  <p>Spain and Portugal are comparison cases, not part of Latin America. Their results are separate from the Atlas’s regional maps, timelines, and totals.</p>
  <p class="ib-source"><a href="https://www.loc.gov/exhibits/1492/eurocla.html">Library of Congress: historical sources on Iberian expansion in the Americas</a></p>
  <p><a href="/countries">Browse Latin American countries</a></p>
</section>
</div>"""
    (target / 'iberia.html').write_text(page_shell('Iberian peers · Latin America Election Atlas', 'Compare selected parliamentary elections and democratic transitions in Spain and Portugal.', '/iberia', body, ASSETS), encoding='utf-8')
    copyfile(HERE / 'iberia-v1.css', target / 'iberia-v1.css')
