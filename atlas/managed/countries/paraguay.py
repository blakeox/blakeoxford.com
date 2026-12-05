"""Paraguay's elected governors and departmental boards by ballot and year."""
from collections import Counter
import csv
from html import escape
import json
from pathlib import Path

from .source_tools.paraguay_departments import DATASET, JUDGMENT, MIRROR

ROUTE = '/countries/pry/departments'
OFFICE = {'governor': 'Governor', 'board': 'Departmental board'}


def load():
    rows = json.loads(Path(__file__).with_name('paraguay-departments.json').read_text(encoding='utf-8'))
    expected = {(date, d, office) for date in ['2018-04-22', '2023-04-30']
                for d in range(1, 18) for office in OFFICE}
    if len(rows) != 68 or {(r['date'], r['department_id'], r['office']) for r in rows} != expected:
        raise ValueError('Expected both offices in all 17 departments in both years')
    awards = Counter()
    for r in rows:
        lists = r['lists']
        seats = sum(x['seats'] for x in lists)
        if (sum(x['votes'] for x in lists) != r['valid']
                or r['valid'] + r['blank'] + r['invalid'] != r['cast']
                or any(0 > x['seats'] or 0 > x['votes'] for x in lists)
                or len({x['id'] for x in lists}) != len(lists)
                or (r['office'] == 'governor' and (seats != 1 or not r['elected_governor']))):
            raise ValueError('Paraguay contest failed totals check')
        awards[r['date'][:4], r['office']] += seats
    if awards != {('2018', 'governor'): 17, ('2023', 'governor'): 17,
                  ('2018', 'board'): 246, ('2023', 'board'): 257}:
        raise ValueError('Paraguay awards do not reconcile')
    return rows


def office_view(row):
    results = ''.join(f'<tr><th scope="row">{escape(r["name"])}</th><td>{r["votes"]:,}</td>'
                      f'<td>{r["votes"]/row["valid"]:.1%}</td><td>{r["seats"]}</td></tr>'
                      for r in row['lists'])
    elected = f'<p>Elected: {escape(row["elected_governor"])}</p>' if row['elected_governor'] else ''
    return (f'<div><h4>{OFFICE[row["office"]]}</h4>{elected}<p>{row["cast"]:,} ballots cast: '
            f'{row["valid"]:,} valid list votes, {row["blank"]:,} blank, {row["invalid"]:,} invalid.</p>'
            '<details><summary>All lists, votes and seats</summary><table><thead><tr>'
            '<th scope="col">Ballot list</th><th scope="col">Votes</th>'
            '<th scope="col">Valid share</th><th scope="col">Seats</th>'
            f'</tr></thead><tbody>{results}</tbody></table></details></div>')


def page(rows, views):
    panels = []
    for i in range(1, 18):
        results = [r for r in rows if r['department_id'] == i]
        years = ''.join(f'<div><h3>{year}</h3>' + ''.join(office_view(r) for r in results
                        if r['date'].startswith(year)) + '</div>' for year in ['2018', '2023'])
        panels.append(f'<details id="pry-department-{i}"' + (' open' if i == 11 else '') +
                      f'><summary>{escape(results[0]["department"])}</summary><div class="pry-split">{years}</div></details>')
    return f'''<div class="ct-page pry-departments"><nav class="ct-breadcrumb" aria-label="Breadcrumb">
<a href="/countries">All countries</a><span aria-hidden="true"> › </span><a href="/countries/pry">Paraguay</a>
<span aria-hidden="true"> › </span><span aria-current="page">Departments</span></nav>
<header class="ct-hero"><p class="eyebrow">Paraguay · Subnational elections</p><h1>Departmental elections</h1>
<p class="sub">Compare governors and departmental boards in all 17 departments, 2018 and 2023.</p>
{views}<div class="ct-actions"><a class="ct-primary" href="{ROUTE}.csv" download>Download CSV</a>
<a href="{ROUTE}.json" download>Download JSON</a></div></header>
<section class="ct-section"><h2>Central split its vote across offices</h2><p>In 2018, the Colorado Party won
the governorship, but tied the Liberal Party at 10 board seats each. In 2023, Ricardo Estigarribia won the
governorship for Concertación Nacional while the Colorado Party won 11 of 21 board seats.</p>
<a href="#pry-department-11">Compare Central’s two elections</a></section>
<section class="ct-section"><h2>Results by department</h2>{''.join(panels)}</section>
<section class="ct-section"><h2>Sources and counting notes</h2>
<p>Vote shares use valid list votes by office; ballots cast also include blank and invalid ballots. The
board figures count elected regular seats, not alternates. Capital and overseas voters are not included in
departmental contests. Registered turnout is not shown here.</p>
<p>Detailed counts use a pinned mirror derived from the <a href="{DATASET}">TSJE district data</a>.
We reconciled all boards to the elected roster and recalculated seat allocations. The 2023 signed court
return independently confirms both Central tallies. The 2018 court ruling is available, but we
have not independently verified the detailed signed 2018 vote tables, and some national yearbook
ballot-category totals differ. The 2018 detailed counts are labeled mirror-derived rather than signed.</p>
<ul><li><a href="{MIRROR}">Pinned returns, rosters and provenance</a></li>
<li><a href="{JUDGMENT}#page=158">2018 court ruling</a></li>
<li><a href="{JUDGMENT}#page=265">2023 Central governor and board court return</a></li></ul></section></div>'''


def build_paraguay(target, page_shell, views, assets):
    rows = load()
    base = target / ROUTE.lstrip('/')
    base.parent.mkdir(exist_ok=True)
    base.with_suffix('.html').write_text(page_shell('Paraguay departmental elections',
        'Compare governors and departmental boards throughout Paraguay in 2018 and 2023.', ROUTE,
        page(rows, views), '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets), encoding='utf-8')
    base.with_suffix('.json').write_text(json.dumps({'source_type': 'TSJE-derived pinned district mirror',
        'source': MIRROR, 'contests': rows}, ensure_ascii=False) + '\n', encoding='utf-8')
    cols = ('date', 'department_id', 'department', 'office', 'elected_governor', 'valid', 'blank', 'invalid', 'cast')
    with base.with_suffix('.csv').open('w', newline='', encoding='utf-8') as out:
        writer = csv.writer(out)
        writer.writerow([*cols, 'list_id', 'list_number', 'list_name', 'list_votes', 'seats'])
        for row in rows:
            for slate in row['lists']:
                writer.writerow([*(row[k] for k in cols), *slate.values()])

