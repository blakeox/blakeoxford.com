"""Municipal elections before and after El Salvador's municipal consolidation."""
from collections import Counter, defaultdict
from html import escape
from pathlib import Path
import csv
import json

ROUTE = '/countries/slv/municipal'
DATES = {2021: '2021-02-28', 2024: '2024-03-03'}
TSE = {2021: 'https://oet.tse.gob.sv/publico/documentos/32', 2024: 'https://oet.tse.gob.sv/publico/documentos/33'}
LAW = 'https://www.jurisprudencia.gob.sv/DocumentosBoveda/D/2/2020-2029/2023/06/F9625.PDF'
DEPARTMENTS = ('San Salvador', 'Santa Ana', 'San Miguel', 'La Libertad', 'Usulután',
    'Sonsonate', 'La Unión', 'La Paz', 'Chalatenango', 'Cuscatlán', 'Ahuachapán', 'Morazán',
    'San Vicente', 'Cabañas')
CONTROLS = {2021: (262, 2644902, 1424, 1048), 2024: (44, 1616216, 196, 176)}
WINNERS = {
    2021: {'N': 116, 'ARENA': 34, 'FMLN': 30, 'GANA': 27, 'N-CD': 23, 'PCN': 14,
           'N-GANA': 9, 'PDC': 3, 'N-PCN-GANA': 2, 'N-CD-GANA': 1, 'ARENA-PCN': 1, 'N-PCN': 1, 'VAMOS': 1},
    2024: {'N': 26, 'GANA': 6, 'PDC': 4, 'PCN': 3, 'N-CD': 2, 'ARENA': 1, 'FS': 1, 'PCN-PDC': 1},
}


def load():
    cycles = {}
    for year, (count, valid, titular, substitute) in CONTROLS.items():
        rows = json.loads(Path(__file__).with_name(f'salvador-municipal-{year}.json').read_text())
        keys = {(row[0], row[1]) for row in rows}
        if (len(rows) != count or len(keys) != count or {d for d, _ in keys} != set(range(1, 15))
                or [sum(row[i] for row in rows) for i in (3, 4, 5)] != [valid, titular, substitute]):
            raise ValueError(f'{year} municipal totals do not reconcile')
        winners = Counter()
        for dept, district, name, votes, regidores, alternates, *rest in rows:
            results = rest[-1]
            if (len({r[0] for r in results}) != len(results)
                    or [sum(r[i] for r in results) for i in range(1, 6)] != [votes, 1, 1, regidores, alternates]
                    or any(mayor not in (0, 1) or sindico not in (0, 1) or min(v, r, s) < 0
                           for _, v, mayor, sindico, r, s in results)):
                raise ValueError(f'{year} invalid allocation for {dept}/{district} {name}')
            winners.update(r[0] for r in results if r[2] == 1)
        if winners != WINNERS[year]:
            raise ValueError(f'{year} mayors differ from official national winner summary')
        cycles[year] = rows
    if {(r[0], r[6]) for r in cycles[2021]} != {(r[0], r[1]) for r in cycles[2024]}:
        raise ValueError('Boundary crosswalk must cover every current council')
    capital = [r for r in cycles[2021] if (r[0], r[6]) == (1, 4)]
    if len(capital) != 5 or sum(r[3] for r in capital) != 342515:
        raise ValueError('San Salvador Centro predecessor control')
    return cycles


def results_table(row, year):
    name, valid = row[2:4]
    rows = ''.join(f'<tr><th scope="row">{escape(label)}</th><td>{votes:,}</td><td>{votes / valid:.1%}</td>'
                   f'<td>{m}</td><td>{si}</td><td>{r}</td><td>{s}</td></tr>'
                   for label, votes, m, si, r, s in row[-1])
    return (f'<p>{valid:,} valid votes</p><div class="slv-table" tabindex="0" role="region" aria-label="{escape(name)} {year} results">'
            '<table><thead><tr><th scope="col">List</th><th scope="col">Votes</th><th scope="col">Share</th>'
            '<th scope="col">Mayor</th><th scope="col">Síndico</th><th scope="col">Councilors</th>'
            f'<th scope="col">Substitutes</th></tr></thead><tbody>{rows}</tbody></table></div>')


def page(cycles, views):
    predecessors = defaultdict(list)
    for row in cycles[2021]:
        predecessors[(row[0], row[6])].append(row)
    sections = []
    for i, dept in enumerate(DEPARTMENTS, 1):
        municipalities = []
        for row in (r for r in cycles[2024] if r[0] == i):
            key = f'municipality-{i}-{row[1]}'
            old = predecessors[(i, row[1])]
            prior = ''.join(f'<details><summary>{escape(r[2])}</summary>{results_table(r, 2021)}</details>'
                            for r in sorted(old, key=lambda r:r[2]))
            municipalities.append(f'<details><summary>{escape(row[2])}</summary><div id="{key}">'
                                  f'<h3>2024 council</h3>{results_table(row, 2024)}'
                                  f'<h3>2021 councils on these boundaries</h3>{prior}</div></details>')
        sections.append(f'<section class="ct-section" aria-labelledby="slv-dept-{i}"><h2 id="slv-dept-{i}">{dept}</h2>'
                        f'{"".join(municipalities)}</section>')
    jump = ''.join(f'<a href="#slv-dept-{i}">{dept}</a>' for i, dept in enumerate(DEPARTMENTS, 1))
    return f'''<div class="ct-page slv-municipal"><nav class="ct-breadcrumb" aria-label="Breadcrumb">
<a href="/countries">All countries</a><span aria-hidden="true">›</span><a href="/countries/slv">El Salvador</a>
<span aria-hidden="true">›</span><span aria-current="page">Municipal elections</span></nav>
<header class="ct-hero"><p class="eyebrow">El Salvador · Subnational elections</p><h1>Municipal elections</h1>
<p class="sub">Explore party votes and council seats in 262 municipalities in 2021 and 44 consolidated municipalities in 2024.</p>
{views}<div class="ct-actions"><a class="ct-primary" href="{ROUTE}.csv" download>Download CSV</a>
<a href="{ROUTE}.json" download>Download JSON</a></div></header>
<section class="ct-section"><h2>Same place, different councils</h2>
<p>The 262 former municipalities became districts of 44 new municipalities. Each 2024 result below is paired with its separate 2021 predecessor councils. The 14 departments group the results; their governors are appointed.</p>
<p><a href="#municipality-1-4">San Salvador Centro</a> had 192,389 valid votes in 2024. Its five predecessor municipalities had 342,515 valid votes in total in 2021. That is not a 2021 consolidated election or a turnout comparison.</p></section>
<nav class="ct-jump" aria-label="Jump to department">{jump}</nav>
{''.join(sections)}
<section class="ct-section"><h2>Sources and definitions</h2>
<p>Regidores are councilors. Substitutes are reported separately, and the mayor and síndico are separate offices.
List abbreviations follow the electoral authority: N is Nuevas Ideas, and coalition labels such as N-CD are distinct lists.
Shares use valid votes; turnout and named rosters are not included.</p>
<ul><li><a href="{TSE[2021]}">TSE 2021 municipal results, Annex X</a></li>
<li><a href="{TSE[2024]}">TSE 2024 municipal results, Annex 12</a></li>
<li><a href="{LAW}">Municipal restructuring law, Decree 762 as amended</a></li></ul></section></div>'''


def build_salvador_municipal(target, page_shell, views, assets):
    cycles = load()
    base = target / 'countries/slv/municipal'
    base.parent.mkdir(exist_ok=True)
    base.with_suffix('.html').write_text(page_shell('El Salvador municipal elections',
        'Official municipal votes and council seats on 2021 and 2024 election boundaries.', ROUTE,
        page(cycles, views), '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets), encoding='utf-8')
    payload = {'sources': {'results': TSE, 'boundary_crosswalk': LAW}, 'contests': []}
    for year, rows in cycles.items():
        for row in rows:
            dept, ident, name, valid, titular, substitute = row[:6]
            payload['contests'].append({'election_date': DATES[year], 'department': DEPARTMENTS[dept-1],
                'department_id': dept, 'municipality_id_in_cycle': ident, 'municipality': name, 'valid_votes': valid,
                '2024_municipality_id': row[6] if year == 2021 else ident,
                'titular_councilors': titular, 'substitute_councilors': substitute,
                'lists': [dict(zip(('list','votes','mayor','sindico','titular','substitute'), r)) for r in row[-1]]})
    base.with_suffix('.json').write_text(json.dumps(payload, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    with base.with_suffix('.csv').open('w', encoding='utf-8', newline='') as out:
        w = csv.writer(out)
        w.writerow(['election_date','department_id','department','municipality_id_in_cycle','municipality',
                    '2024_municipality_id','valid_votes','list','votes','mayor','sindico','titular','substitute'])
        for c in payload['contests']:
            stem = [c[key] for key in ('election_date','department_id','department','municipality_id_in_cycle',
                    'municipality','2024_municipality_id','valid_votes')]
            for row in c['lists']:
                w.writerow(stem + list(row.values()))
