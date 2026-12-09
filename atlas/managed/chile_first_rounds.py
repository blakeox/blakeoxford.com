"""Build certified Chile first-round national and regional results."""
import csv
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

DATA = Path(__file__).with_name('chile-first-rounds.json')
ROUTE = '/countries/chl/first-rounds'
EXPECTED = {'2021-11-21': (7, 7028345), '2025-11-16': (8, 12975034)}


def load_data():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    cycles = data['cycles']
    if data['country'] != 'CHL' or [c['date'] for c in cycles] != list(EXPECTED):
        raise ValueError('Invalid Chile first-round scope')
    names = [a['name'] for a in cycles[0]['areas']]
    for cycle in cycles:
        if [a['name'] for a in cycle['areas']] != names:
            raise ValueError('Region labels differ between cycles')
        if any(urlsplit(cycle[k]).scheme != 'https' or not urlsplit(cycle[k]).netloc for k in ('source', 'decision')):
            raise ValueError('Invalid source URL')
        count, valid_total = EXPECTED[cycle['date']]
        if len(cycle['names']) != count or len(set(cycle['names'])) != count or any(not isinstance(n, str) or not n.strip() for n in cycle['names']):
            raise ValueError('Invalid candidate list')
        areas = cycle['areas']
        if len(areas) != 17 or [a['id'] for a in areas] != list(range(1, 18)):
            raise ValueError('Missing Chile region')
        for area in areas:
            values = area['values']
            if len(values) != count+5 or any(type(v) is not int or v < 0 for v in values):
                raise ValueError('Invalid regional return')
            votes, null, blank, valid, cast, registered = values[:count], *values[count:]
            if sum(votes) != valid or valid + null + blank != cast or cast > registered or area['overseas'] != (area['id'] == 17):
                raise ValueError('Unreconciled regional return')
        national = [sum(a['values'][i] for a in areas) for i in range(count+5)]
        if national != cycle['national'] or national[count+2] != valid_total:
            raise ValueError('Unreconciled national return')
    return data


def result_details(cycle, values, area, opened=False):
    count = len(cycle['names'])
    valid = values[count+2]
    candidates = sorted(zip(cycle['names'], values[:count]), key=lambda x: -x[1])
    rows = ''.join(f'<tr><th scope="row">{escape(name)}</th><td>{votes:,}</td><td>{100*votes/valid:.2f}%</td></tr>' for name, votes in candidates)
    return (f'<details class="chl-first-year"{" open" if opened else ""}><summary>{cycle["date"][:4]} · {valid:,} valid votes</summary>'
            f'<table><caption>{escape(area)} · {cycle["date"]}</caption><thead><tr><th scope="col">Candidate</th><th scope="col">Votes</th><th scope="col">Valid share</th></tr></thead><tbody>{rows}</tbody></table>'
            f'<p>{values[count]:,} null · {values[count+1]:,} blank · {values[count+3]:,} ballots cast · {values[count+4]:,} registered</p></details>')


def build_chile_first_rounds(target, shell, nav, assets):
    data = load_data()
    page = target / 'countries/chl'
    page.mkdir(parents=True, exist_ok=True)
    (page / 'first-rounds.json').write_bytes(DATA.read_bytes())
    with (page / 'first-rounds.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['date', 'area_id', 'area', 'overseas', 'candidate', 'candidate_votes', 'valid_votes', 'null', 'blank', 'cast', 'registered'])
        for cycle in data['cycles']:
            count = len(cycle['names'])
            for area in [{'id': 0, 'name': 'National including abroad', 'overseas': False, 'values': cycle['national']}, *cycle['areas']]:
                values = area['values']
                for name, votes in zip(cycle['names'], values[:count], strict=True):
                    writer.writerow([cycle['date'], area['id'], area['name'], area['overseas'], name, votes, values[count+2], values[count], values[count+1], values[count+3], values[count+4]])
    national = ''.join(result_details(c, c['national'], 'National including abroad', True) for c in data['cycles'])
    sections = []
    for i, area in enumerate(data['cycles'][0]['areas']):
        name = area['name']
        results = ''.join(result_details(c, c['areas'][i]['values'], name) for c in data['cycles'])
        sections.append(f'<details class="panel chl-first-region" id="region-{area["id"]}"><summary>{escape(name)}</summary><div class="chl-first-grid">{results}</div></details>')
    sources = ''.join(f'<li>{c["date"][:4]}: <a href="{escape(c["decision"], quote=True)}">Tribunal decision</a> · <a href="{escape(c["source"], quote=True)}">Official regional workbook</a></li>' for c in data['cycles'])
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Chile · Presidential elections</p><h1>First rounds by region, 2021 and 2025</h1>
<p class="sub">Explore the certified first-round candidate votes in all 16 regions and abroad.</p>{nav}</header>
<section class="ct-section"><h2>National results</h2><p>Jeannette Jara led the 2025 first round; José Antonio Kast won the later runoff. First-round leaders do not necessarily win the presidency.</p><div class="chl-first-grid">{national}</div>
<p><a href="{ROUTE}.csv">Download CSV</a> · <a href="{ROUTE}.json">View data and provenance JSON</a> · <a href="/countries/chl/runoffs">Explore the runoffs by commune</a></p></section>
<section class="ct-section"><h2>Explore the regions and overseas vote</h2><p>Open a region, then open either election for all candidates. These are presidential votes by region, not regional-office results.</p>{''.join(sections)}</section>
<section class="ct-section"><h2>Sources and definitions</h2><ul>{sources}</ul><p>Candidate shares use valid votes and exclude null and blank ballots. National totals include votes abroad. Voting was voluntary in 2021 and compulsory within Chile in 2025; these aggregates do not show individual voter changes.</p>
<p>The 2021 tribunal decision’s prose states 7,082,345 valid votes, while its result table and the official workbook sum to 7,028,345; this page uses the reconciled table. The overseas sheets note that Haiti’s polling station did not open in 2021 and that stations in Haiti and Jordan did not open in 2025.</p></section></div>'''
    (page / 'first-rounds.html').write_text(shell('Chile presidential first rounds by region', 'Certified 2021 and 2025 first-round presidential votes in every Chilean region and abroad.', ROUTE, body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/chile-first-rounds-v1.css">'), encoding='utf-8')
    (target / 'chile-first-rounds-v1.css').write_text(Path(__file__).with_name('chile-first-rounds-v1.css').read_text(), encoding='utf-8')
