"""Belize municipal results from the Elections and Boundaries Commission."""
from collections import Counter
from html import escape
from pathlib import Path
import csv
import json

ROUTE = '/countries/blz/municipal'
SOURCE = 'https://elections.gov.bz/municipal-election-results/'
ABSTRACT = 'https://sib.org.bz/wp-content/uploads/2025_Abstract_of_Statistics.pdf#page=136'
DATES = {2021: '2021-03-03', 2024: '2024-03-06'}
CONTROLS = {2021: (94890, 54076, 57, 1), 2024: (101190, 58158, 53, 5)}


def load():
    rows = json.loads(Path(__file__).with_name('belize-municipal.json').read_text())
    if len(rows) != 9 or len({r['name'] for r in rows}) != 9:
        raise ValueError('Belize municipal coverage must include all nine councils')
    totals = {year: Counter() for year in DATES}
    for muni in rows:
        if [r['year'] for r in muni['records']] != list(DATES):
            raise ValueError('Both cycles must be present for each municipality')
        for result in muni['records']:
            members = result['list']
            marks = sum(v for _, is_mayor, v, _, _ in members if is_mayor)
            council_size = 10 if muni['name'] == 'Belize City' else 6
            mayor = [r for r in members if r[1] and r[3]]
            if (len(mayor) != 1 or sum(not r[1] and r[3] for r in members) != council_size
                    or sum(result['councillors'].values()) != council_size
                    or not 0 < marks <= result['cast'] <= result['eligible']
                    or mayor[0][2] != max(r[2] for r in members if r[1])):
                raise ValueError(f'Invalid election returns for {muni["name"]}')
            if result['year'] == 2024:
                if (mayor[0][4] != result['mayor_party'] or Counter(
                        r[4] for r in members if not r[1] and r[3]) != Counter(result['councillors'])):
                    raise ValueError('Elected party totals differ from candidate rows')
            result['mayor_marks'] = marks
            totals[result['year']].update({'eligible': result['eligible'], 'cast': result['cast'],
                **result['councillors'], 'pup_mayors': result['mayor_party'] == 'PUP'})
    for year, target in CONTROLS.items():
        if tuple(totals[year][k] for k in ('eligible', 'cast', 'PUP', 'UDP')) != target or totals[year]['pup_mayors'] != 8:
            raise ValueError(f'{year} totals differ from the Belize statistical abstract')
    return rows


def candidate_table(records, denominator=None):
    headings = '<th scope="col">Candidate (surname first)</th><th scope="col">Party</th><th scope="col">Marks</th>'
    if denominator is not None:
        headings += '<th scope="col">Share</th>'
    rows = []
    for name, is_mayor, marks, elected, party in sorted(records, key=lambda r: -r[2]):
        share = f'<td>{marks / denominator:.1%}</td>' if denominator is not None else ''
        rows.append(f'<tr><th scope="row">{escape(name)}{" · elected" if elected else ""}</th>'
                    f'<td>{escape(party or "—")}</td><td>{marks:,}</td>{share}</tr>')
    return f'<table><thead><tr>{headings}</tr></thead><tbody>{"".join(rows)}</tbody></table>'


def result_html(result):
    year, eligible, cast, councillors, members = (result[k] for k in ('year', 'eligible', 'cast', 'councillors', 'list'))
    mayors = [r for r in members if r[1]]
    councils = [r for r in members if not r[1]]
    return (f'<div><h3>{year}</h3><p>Turnout: {cast / eligible:.1%} ({cast:,} of {eligible:,}).</p>'
            f'<p>Mayor: {result["mayor_party"]}. Councillors: PUP {councillors["PUP"]}, UDP {councillors["UDP"]}.</p>'
            f'{candidate_table(mayors, result["mayor_marks"])}<details><summary>All councillor candidates</summary>'
            f'{candidate_table(councils)}</details><p><a href="{result["source"]}">{year} official return</a></p></div>')


def page(rows, views):
    groups = ''.join(f'<details><summary>{escape(r["name"])}</summary><div id="blz-muni-{i}" class="blz-split">'
                     f'{"".join(map(result_html, r["records"]))}</div></details>' for i, r in enumerate(rows))
    si = next(i for i, r in enumerate(rows) if r['name'] == 'San Ignacio/Santa Elena')
    return f'''<div class="ct-page blz-municipal"><nav class="ct-breadcrumb" aria-label="Breadcrumb">
<a href="/countries">All countries</a> <span aria-hidden="true">›</span> <a href="/countries/blz">Belize</a>
<span aria-hidden="true">›</span> <span aria-current="page">Municipal elections</span></nav>
<header class="ct-hero"><p class="eyebrow">Belize · Subnational elections</p><h1>Municipal elections</h1>
<p class="sub">Compare mayoral votes, councillor seats, and turnout in all nine municipalities in 2021 and 2024.</p>
{views}<div class="ct-actions"><a class="ct-primary" href="{ROUTE}.csv" download>Download CSV</a>
<a href="{ROUTE}.json" download>Download JSON</a><a href="/upcoming#blz-municipal">2027 date</a></div></header>
<section class="ct-section"><h2>Where the council changed</h2>
<p>In <a href="#blz-muni-{si}">San Ignacio/Santa Elena</a>, UDP mayor Earl Trapp expanded his winning margin from 61 to 908 mayoral marks. The UDP went from one of six councillors to five.</p>
<p>Showing the municipal tier only. Village councils are elected separately; national districts are not city or town councils.</p></section>
<section class="ct-section"><h2>Results by municipality</h2>{groups}</section>
<section class="ct-section"><h2>How to read these results</h2>
<p>Voters could mark a mayor and multiple councillors. Mayoral shares divide each candidate’s marks by all mayor marks, not by all marks on the ballot or by ballots cast. Councillor marks are not turnout. The 2021 combined return does not label candidate parties; the displayed winning party and seat totals come from the statistical abstract.</p>
<ul><li><a href="{SOURCE}">Elections and Boundaries Department: official municipal results</a></li>
<li><a href="{ABSTRACT}">Statistical Institute of Belize: 2025 Abstract, municipal tables</a></li></ul></section></div>'''


def build_belize(target, page_shell, views, assets):
    rows = load()
    base = target / 'countries/blz/municipal'
    base.parent.mkdir(exist_ok=True)
    base.with_suffix('.html').write_text(page_shell('Belize municipal elections',
        'Official 2021 and 2024 election results for all nine Belize municipal councils.', ROUTE, page(rows, views),
        '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets), encoding='utf-8')
    fields = ('name', 'office', 'marks', 'elected', 'party_as_printed')
    data = []
    for m in rows:
        for r in m['records']:
            data.append({'municipality': m['name'], 'election_date': DATES[r['year']], 'eligible': r['eligible'],
                'ballots_cast': r['cast'], 'mayor_party': r['mayor_party'], 'mayor_marks': r['mayor_marks'],
                'pup_councillors': r['councillors']['PUP'], 'udp_councillors': r['councillors']['UDP'],
                'source': r['source'], 'candidates': [dict(zip(fields, (name, 'mayor' if m else 'councillor', v, e, p)))
                    for name, m, v, e, p in r['list']]})
    base.with_suffix('.json').write_text(json.dumps({'aggregate_source': ABSTRACT, 'contests': data},
        ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    with base.with_suffix('.csv').open('w', newline='', encoding='utf-8') as out:
        writer = csv.writer(out)
        writer.writerow([k for k in data[0] if k != 'candidates'] + list(fields))
        for row in data:
            for candidate in row['candidates']:
                writer.writerow([v for k, v in row.items() if k != 'candidates'] + list(candidate.values()))
