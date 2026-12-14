"""Haiti's 2016 preliminary presidential returns by department."""
from election_disclosures import STYLESHEET_LINK
import csv
import json
from html import escape
from pathlib import Path

DATA = Path(__file__).with_name('haiti-2016-preliminary.json')
DEPARTMENTS = ('Artibonite', 'Centre', 'Grand Anse', 'Nippes', 'Nord', 'Nord-Est', 'Nord-Ouest', 'Ouest', 'Sud', 'Sud-Est')
TOTALS = (130085, 81840, 55170, 47625, 124899, 53407, 58852, 363017, 82592, 72159)
FINAL = 'https://www.eeas.europa.eu/sites/default/files/eem_final_report.pdf#page=42'


def load_data():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    candidates = data['candidates']
    if (data['country'] != 'HTI' or data['date'] != '2016-11-20' or data['status'] != 'preliminary' or
            tuple(data['departments']) != DEPARTMENTS or tuple(data['department_totals']) != TOTALS or
            len(candidates) != 28 or len({c['name'] for c in candidates}) != 28 or
            [c['total'] for c in candidates if c.get('no_candidate') is True] != [7234]):
        raise ValueError('Invalid Haiti preliminary return scope')
    for c in candidates:
        if (not isinstance(c['name'], str) or not c['name'].strip() or len(c['votes']) != 10 or
                any(type(v) is not int or v < 0 for v in c['votes']) or type(c['total']) is not int or sum(c['votes']) != c['total']):
            raise ValueError('Haiti candidate row does not reconcile')
    if [sum(c['votes'][i] for c in candidates) for i in range(10)] != list(TOTALS) or sum(c['total'] for c in candidates) != 1069646:
        raise ValueError('Haiti department totals do not reconcile')
    return data


def build_haiti_departments(target, shell, nav, assets):
    data = load_data()
    target = Path(target); dest = target / 'countries/hti'; dest.mkdir(parents=True, exist_ok=True)
    (dest / 'departments.json').write_bytes(DATA.read_bytes())
    with (dest / 'departments.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['date', 'status', 'department', 'choice', 'votes', 'department_valid_votes'])
        for i, area in enumerate(DEPARTMENTS):
            for c in data['candidates']:
                w.writerow([data['date'], data['status'], area, c['name'], c['votes'][i], TOTALS[i]])
    sections = []
    for i, area in enumerate(DEPARTMENTS):
        result = sorted(data['candidates'], key=lambda c: -c['votes'][i])
        rows = ''.join(f'<tr><th scope="row">{escape(c["name"])}</th><td>{c["votes"][i]:,}</td><td>{100*c["votes"][i]/TOTALS[i]:.2f}%</td></tr>' for c in result)
        sections.append(f'<details class="panel election-disclosure-region" id="department-{i+1}"><summary>{escape(area)} · {TOTALS[i]:,} preliminary valid votes</summary><div class="election-disclosure-year"><table><caption>{escape(area)} · preliminary valid votes</caption><thead><tr><th scope="col">Candidate or no candidate</th><th scope="col">Votes</th><th scope="col">Department share</th></tr></thead><tbody>{rows}</tbody></table></div></details>')
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Haiti · Presidential election</p><h1>2016 preliminary votes by department</h1><p class="sub">Explore the election council’s preliminary valid votes in all ten departments.</p>{nav}</header>
<section class="ct-section"><h2>Read these results carefully</h2><p><strong>Preliminary, not final:</strong> the scanned council table reports 1,069,646 valid votes across 27 candidates and 7,234 no-candidate choices. The later final national tally reports 1,062,839 valid votes, including 7,203 “no candidate” choices. These are different stages and denominators; do not add the preliminary departments to the final national result.</p><p>Shares below use all 27 candidates and no-candidate choices in each department. The source’s printed percentages use the national total instead. Neither measure is turnout or a share of registered voters.</p><p><a href="/countries/hti/departments.csv">Download preliminary CSV</a> · <a href="/countries/hti/departments.json">Download preliminary JSON</a> · <a href="/compare-countries?first=HTI">Compare Haiti’s final national result</a></p></section>
<section class="ct-section"><h2>Explore departments</h2><p>Open a department to see all 27 candidates and the no-candidate choice, as shares of that department’s preliminary valid votes.</p>{''.join(sections)}</section>
<section class="ct-section"><h2>Sources and limitations</h2><p><a href="{escape(data['source'], quote=True)}">Preliminary council table, reproduced by HaïtiLibre</a> · <a href="{FINAL}">Final national council tally, reproduced in the EU mission report</a> · <a href="https://www.oas.org/en/media_center/press_release.asp?sCodigo=E-233%2F17">OAS observation statement</a>.</p><p>The departmental source is a scan of the preliminary table; a final departmental breakdown is not indexed here. The national final tally includes a separate no-candidate category. The table does not provide ballots cast or registered voters, so those figures are not inferred.</p></section></div>'''
    html = shell('Haiti preliminary presidential votes by department', 'Explore Haiti’s 2016 preliminary presidential votes in all ten departments.', '/countries/hti/departments', body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css">' + STYLESHEET_LINK)
    (dest / 'departments.html').write_text(html, encoding='utf-8')
