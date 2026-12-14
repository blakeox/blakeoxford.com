"""Bolivia 2025 official presidential returns and overseas runoff geography."""
from election_disclosures import STYLESHEET_LINK
import csv
import json
from html import escape
from pathlib import Path

DATA = Path(__file__).with_name('bolivia-2025-runoff.json')
DEPARTMENTS = ('Chuquisaca', 'La Paz', 'Cochabamba', 'Oruro', 'Potosí', 'Tarija', 'Santa Cruz', 'Beni', 'Pando')
COUNTRIES = ('Alemania', 'Argentina', 'Bélgica', 'Brasil', 'Chile', 'Colombia', 'Costa Rica', 'Ecuador', 'España', 'Estados Unidos', 'Francia', 'Gran Bretaña', 'Italia', 'Japón', 'México', 'Países Bajos', 'Panamá', 'Paraguay', 'Perú', 'Suecia', 'Suiza', 'Uruguay')
NATIONAL = (3519534, 2884661, 6404195, 49769, 317847, 6771811)
DOMESTIC = (3430458, 2822152, 6252610, 48368, 311117, 6612095)
OVERSEAS = (89076, 62509, 151585, 1401, 6730, 159716)


def valid_row(row):
    return len(row) == 6 and all(type(v) is int and v >= 0 for v in row) and row[0] + row[1] == row[2] and sum(row[2:5]) == row[5]


def sum_rows(rows):
    return tuple(sum(r['votes'][i] for r in rows) for i in range(6))


def load_bolivia():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    if d['country'] != 'BOL' or tuple(x['name'] for x in d['departments']) != DEPARTMENTS or tuple(x['name'] for x in d['overseas']) != COUNTRIES:
        raise ValueError('Invalid Bolivia geographic scope')
    first = d['first_candidates']
    if len(first) != 8 or len({c[0] for c in first}) != 8 or any(type(c[2]) is not int or c[2] < 0 for c in first) or sum(c[2] for c in first) != 5356534:
        raise ValueError('Bolivia first-round totals do not reconcile')
    for group in d['departments'] + d['overseas']:
        if not valid_row(group['votes']):
            raise ValueError('Invalid Bolivia area totals')
        if 'cities' in group:
            if not group['cities'] or len({c['name'] for c in group['cities']}) != len(group['cities']) or any(not valid_row(c['votes']) for c in group['cities']) or sum_rows(group['cities']) != tuple(group['votes']):
                raise ValueError('Bolivia overseas locations do not reconcile')
    if sum_rows(d['departments']) != DOMESTIC or sum_rows(d['overseas']) != OVERSEAS or tuple(a+b for a,b in zip(DOMESTIC,OVERSEAS,strict=True)) != NATIONAL:
        raise ValueError('Bolivia runoff totals do not reconcile')
    return d


def build_bolivia_runoff(target, shell, nav, assets):
    d = load_bolivia(); dest = Path(target) / 'countries/bol'; dest.mkdir(parents=True, exist_ok=True)
    (dest / 'runoff-2025.json').write_text(json.dumps({**d, 'national': NATIONAL, 'domestic': DOMESTIC, 'overseas_total': OVERSEAS}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (dest / 'runoff-2025.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['date','scope','parent','area','pdc_votes','libre_votes','valid','blank','invalid','ballots_cast','source'])
        for scope, name, values in [('national', 'National including overseas', NATIONAL), ('domestic', 'Domestic', DOMESTIC), ('overseas_total', 'Overseas', OVERSEAS)]:
            w.writerow(['2025-10-19',scope,'',name,*values,d['runoff_source']])
        for scope, groups in [('department',d['departments']),('overseas_country',d['overseas'])]:
            for g in groups:
                w.writerow(['2025-10-19',scope,'',g['name'],*g['votes'],d['runoff_source']])
                for city in g.get('cities',[]):
                    w.writerow(['2025-10-19','overseas_location',g['name'],city['name'],*city['votes'],d['runoff_source']])
    def result(row):
        p,l,v,b,n,cast = row
        return f'<p>PDC · Rodrigo Paz: <strong>{p:,}</strong> ({100*p/v:.2f}% of valid votes)<br>LIBRE · Jorge Quiroga: <strong>{l:,}</strong> ({100*l/v:.2f}% of valid votes)</p><p>{v:,} valid · {b:,} blank · {n:,} invalid · {cast:,} ballots cast</p>'
    departments = ''.join(f'<details class="panel election-disclosure-region"><summary>{escape(g["name"])}</summary>{result(g["votes"])}</details>' for g in d['departments'])
    countries = []
    for i,g in enumerate(d['overseas'],1):
        cities = ''.join(f'<tr><th scope="row">{escape(c["name"])}</th><td>{c["votes"][0]:,}</td><td>{c["votes"][1]:,}</td><td>{c["votes"][2]:,}</td></tr>' for c in g['cities'])
        countries.append(f'<details class="panel election-disclosure-region" id="overseas-{i}"><summary>{escape(g["name"])}</summary>{result(g["votes"])}<div class="election-disclosure-year"><table><caption>{escape(g["name"])} · overseas locations</caption><thead><tr><th scope="col">Location</th><th scope="col">PDC</th><th scope="col">LIBRE</th><th scope="col">Valid</th></tr></thead><tbody>{cities}</tbody></table></div></details>')
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Bolivia · Presidential election</p><h1>2025 presidential runoff</h1><p class="sub">Explore official runoff results in all nine departments and overseas voting countries and locations.</p>{nav}</header>
<section class="ct-section"><h2>National result · 19 October</h2><p>Rodrigo Paz Pereira won the runoff. Candidate shares below use valid votes; blank and invalid ballots are separate. National totals include overseas votes.</p>{result(NATIONAL)}<p><a href="/countries/bol/runoff-2025.csv">Download area CSV</a> · <a href="/countries/bol/runoff-2025.json">Download data JSON</a> · <a href="/compare-countries?first=BOL">Compare Bolivia</a></p></section>
<section class="ct-section"><h2>Departments</h2><p>Open a department to see its runoff totals. Municipal results are not yet indexed in this view.</p>{departments}</section>
<section class="ct-section"><h2>Overseas voting</h2><p>Overseas totals are separate from domestic departments. Open a country to see its reported voting locations.</p>{result(OVERSEAS)}{''.join(countries)}</section>
<section class="ct-section"><h2>Sources and limitations</h2><p>The <a href="{escape(d['runoff_source'],quote=True)}">Supreme Electoral Tribunal’s official runoff publication</a> provides the department, country and location totals; each level reconciles to its parent and to the national count. The <a href="{escape(d['first_source'],quote=True)}">official first-round publication</a> is used in the national comparisons.</p><p>Location names follow the tribunal’s election reporting; they are not necessarily current administrative boundaries. First-round local returns and domestic municipal results are not indexed here. The 2019 election was annulled and is excluded from the comparable series.</p></section></div>'''
    html = shell('Bolivia 2025 presidential runoff · Election Atlas', 'Official 2025 Bolivia runoff results by department and overseas location.', '/countries/bol/runoff-2025', body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css">' + STYLESHEET_LINK)
    (dest / 'runoff-2025.html').write_text(html, encoding='utf-8')
