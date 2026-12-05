"""Build Chile's comparison of decisive regional governor elections."""
import csv
from html import escape
import json
from pathlib import Path

from governors import pct

DATA = Path(__file__).with_name('chile-governors.json')
ROUTE = '/countries/chl/governors'
DATES = {(2021,1): 'May 15–16, 2021', (2021,2): 'June 13, 2021',
         (2024,1): 'October 26–27, 2024', (2024,2): 'November 24, 2024'}


def race_table(race):
    date = DATES[race['year'], race['round']]
    stage = 'Elected in the first round' if race['round'] == 1 else 'Elected in the runoff'
    rows = []
    for rank, c in enumerate(race['candidates']):
        status = ' <strong>(elected)</strong>' if rank == 0 else ''
        rows.append(f'<tr><th scope="row">{escape(c["name"])}{status}</th>'
                    f'<td>{escape(c["pact"] or "Not transcribed")}</td><td>{c["votes"]:,}</td>'
                    f'<td>{pct(c["votes"], race["valid"])}</td></tr>')
    regional_turnout = (f'{pct(race["cast"], race["registered"])} turnout '
                        f'({race["registered"]:,} registered)' if race['registered'] is not None
                        else 'Registered count not transcribed')
    return f'''<section><h3>{date}</h3><p>{stage}. {race["cast"]:,} ballots cast · {regional_turnout}.</p>
<p>{race["blank"]:,} blank · {race["null"]:,} null · <a href="{escape(race["source"]["url"], quote=True)}">TRICEL result</a>.</p>
<div class="ct-table-wrap ct-table" role="region" tabindex="0" aria-label="{date} candidate votes">
<table><caption>Candidate results</caption><thead><tr><th scope="col">Candidate</th>
<th scope="col">Electoral pact</th><th scope="col">Votes</th><th scope="col">Valid share</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div></section>'''


def build_chile_governors(target, shell, nav, assets):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    contests = sorted(data['contests'], key=lambda r: (r['regionCode'], r['year']))
    sections = []
    for code in sorted({r['regionCode'] for r in contests}):
        races = [r for r in contests if r['regionCode'] == code]
        name = escape(races[0]['region'])
        winners = ' · '.join(f'{r["year"]}: {escape(r["candidates"][0]["name"])}' for r in races)
        sections.append(f'<details id="region-{code}" class="gov-state"><summary><strong>{name}</strong>'
                        f'<span>{winners}</span></summary>{"".join(map(race_table, races))}</details>')
    page = target / 'countries/chl'
    page.mkdir(parents=True, exist_ok=True)
    (page / 'governors.json').write_bytes(DATA.read_bytes())
    with (page / 'governors.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(('year','region_code','region','decisive_round','candidate','pact','candidate_votes',
                         'elected','valid','blank','null','cast','registered','source'))
        for r in contests:
            for rank, c in enumerate(r['candidates']):
                writer.writerow([r['year'], r['regionCode'], r['region'], r['round'], c['name'], c['pact'],
                                 c['votes'], rank == 0, *[r[k] for k in ('valid','blank','null','cast','registered')],
                                 r['source']['url']])
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Chile · Regional elections</p>
<h1>Regional governors, 2021 and 2024</h1>
<p class="sub">Compare who was elected in Chile’s 16 regions. These votes elected regional executives, not the president or regional councils.</p>{nav}</header>
<section class="ct-section"><h2>Results by region</h2>
<p>Each cycle shows the round that decided the office. In 2021, 13 regions went to a runoff; in 2024, 11 did. A first-round result and a two-candidate runoff are not directly comparable as measures of party strength.</p>
<p><a href="{ROUTE}.csv" download>Download results CSV</a> · <a href="{ROUTE}.json">View data and provenance JSON</a></p>
{''.join(sections)}</section>
<section class="ct-section"><h2>Sources and definitions</h2>
<p><a href="https://tribunalcalificador.cl/resultados_de_elecciones/">Tribunal Calificador de Elecciones (TRICEL)</a>. Each contest links to its workbook or the signed judgment. If an earlier round led to a runoff, that earlier round is outside this view.</p>
<p>Candidate shares use valid votes. Turnout uses all ballots cast divided by registered electors where the denominator is included. Some counts and pact labels are not yet transcribed.</p></section></div>'''
    (page / 'governors.html').write_text(shell('Chile regional governors, 2021 and 2024',
        'Decisive 2021 and 2024 regional governor election results in all 16 regions.', ROUTE, body,
        assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/governors-v1.css">'),
        encoding='utf-8')
