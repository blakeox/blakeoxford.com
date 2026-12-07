"""Paraguay's elected governors and departmental boards by ballot and year."""
from collections import Counter
import csv
from html import escape
import json
from pathlib import Path

from .source_tools.paraguay_departments import DATASET, MIRROR, SIGNED_RETURN

ROUTE = '/countries/pry/departments'
OFFICE = {'governor': 'Governor', 'board': 'Departmental board'}
SIGNED_2018 = json.loads((Path(__file__).parent / 'source_tools' / 'paraguay-2018-signed-checks.json').read_text(encoding='utf-8'))
CHECKS_2018 = {(c['department_id'], c['office']): c for c in SIGNED_2018['checks']}
if len(CHECKS_2018) != 34:
    raise ValueError('Expected signed controls for all 2018 contests')
# Independent controls checked against the signed T.S.J.E. vote tables.
SIGNED_CHECKS = {
    (1, 'governor'): (10, 3799, 350, 97325,
                       {1: 44265, 3: 44223, 7: 1270, 30: 533, 33: 248, 45: 542, 99: 2095}),
    (1, 'board'): (11, 5127, 348, 96764,
                    {1: 43726, 2: 38755, 5: 929, 7: 1013, 8: 1105, 10: 1899, 30: 403, 33: 324, 99: 3135}),
    (2, 'governor'): (14, 11935, 1101, 162704,
                       {1: 83854, 3: 53989, 10: 4079, 15: 2102, 21: 1632, 30: 1893, 33: 598, 45: 1521}),
    (2, 'board'): (15, 11337, 1101, 162704,
                    {1: 82534, 2: 49066, 5: 1873, 7: 2135, 8: 2002, 10: 3126,
                     30: 1107, 33: 878, 40: 5781, 45: 835, 300: 929}),
    (3, 'governor'): (18, 10043, 438, 155399,
                       {1: 71560, 3: 66016, 10: 2181, 30: 3344, 33: 1817}),
    (3, 'board'): (19, 9879, 438, 155399,
                    {1: 72210, 2: 62819, 5: 1442, 7: 1591, 8: 2091, 10: 1078,
                     15: 801, 30: 1059, 33: 510, 40: 1481}),
    (11, 'governor'): (54, 81802, 3487, 859842,
                        {1: 322215, 3: 343049, 7: 31660, 10: 17438, 15: 13624, 21: 15642,
                         30: 10104, 33: 6209, 45: 14612}),
    (11, 'board'): (54, 110933, 3489, 859841,
                     {1: 321841, 2: 247063, 7: 20681, 8: 30048, 9: 45907, 10: 8999, 15: 8648,
                      21: 12912, 23: 4885, 30: 8729, 33: 3017, 40: 15886, 45: 5665, 300: 11138}),
}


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
        if r['date'] == '2018-04-22':
            control_2018 = CHECKS_2018[r['department_id'], r['office']]
            signed = control_2018['lists']
            supplemental = control_2018.get('supplemental_lists', {})
            if (set(signed) & set(supplemental) or
                    len({x['number'] for x in lists}) != len(lists) or
                    {x['number']: x['votes'] for x in lists} != {**signed, **supplemental} or
                    any(r[k] != control_2018[k] for k in ('blank', 'invalid', 'cast'))):
                raise ValueError('Paraguay 2018 signed control does not reconcile')
            r['signed_control_url'] = f"{SIGNED_2018['source']}#page={control_2018['pages'][0]}"
            r['supplemental_source_url'] = SIGNED_2018['supplemental_source']['url'] + '#page=88' if supplemental else None
            awards[r['date'][:4], r['office']] += seats
            continue
        control = SIGNED_CHECKS.get((r['department_id'], r['office']))
        r['supplemental_source_url'] = None
        if control:
            _, blank, invalid, cast, signed_votes = control
            if ((r['blank'], r['invalid'], r['cast']) != (blank, invalid, cast) or
                    {int(x['number']): x['votes'] for x in lists} != signed_votes):
                raise ValueError('Paraguay signed control does not reconcile')
        r['signed_control_url'] = f'{SIGNED_RETURN}#page={control[0]}' if control else None
        awards[r['date'][:4], r['office']] += seats
    if awards != {('2018', 'governor'): 17, ('2018', 'board'): 246, ('2023', 'governor'): 17, ('2023', 'board'): 257}:
        raise ValueError('Paraguay awards do not reconcile')
    return rows


def office_view(row):
    results = ''.join(f'<tr><th scope="row">{escape(r["name"])}</th><td>{r["votes"]:,}</td>'
                      f'<td>{r["votes"]/row["valid"]:.1%}</td><td>{r["seats"]}</td></tr>'
                      for r in row['lists'])
    elected = f'<p>Elected: {escape(row["elected_governor"])}</p>' if row['elected_governor'] else ''
    source = row['signed_control_url']
    check = f'<p><a href="{escape(source, quote=True)}">Signed result table</a></p>' if source else ''
    if row['supplemental_source_url']:
        check += f'<p>San Pedro board list 1 is absent from the signed scan; its vote count is from the <a href="{escape(row["supplemental_source_url"], quote=True)}">TSJE yearbook</a>.</p>'
    return (f'<div><h4>{OFFICE[row["office"]]}</h4>{elected}<p>{row["cast"]:,} ballots cast: '
            f'{row["valid"]:,} valid list votes, {row["blank"]:,} blank, {row["invalid"]:,} invalid.</p>'
            '<details><summary>All lists, votes and seats</summary><table><thead><tr>'
            '<th scope="col">Ballot list</th><th scope="col">Votes</th>'
            '<th scope="col">Valid share</th><th scope="col">Seats</th>'
            f'</tr></thead><tbody>{results}</tbody></table></details>{check}</div>')


def page(rows, views):
    panels = []
    for i in range(1, 18):
        results = [r for r in rows if r['department_id'] == i]
        offices = ''.join(f'<div><h3>{year}</h3>' + ''.join(office_view(r) for r in results if r['date'].startswith(year)) + '</div>' for year in ('2018', '2023'))
        panels.append(f'<details id="pry-department-{i}"' + (' open' if i == 11 else '') +
                      f'><summary>{escape(results[0]["department"])}</summary><div class="pry-split">{offices}</div></details>')
    return f'''<div class="ct-page pry-departments"><nav class="ct-breadcrumb" aria-label="Breadcrumb">
<a href="/countries">All countries</a><span aria-hidden="true"> › </span><a href="/countries/pry">Paraguay</a>
<span aria-hidden="true"> › </span><span aria-current="page">Departments</span></nav>
<header class="ct-hero"><p class="eyebrow">Paraguay · Subnational elections</p><h1>Departmental elections</h1>
<p class="sub">Compare 2018 and 2023 governor and departmental board elections in all 17 departments.</p>
{views}<div class="ct-actions"><a class="ct-primary" href="{ROUTE}.csv" download>Download CSV</a>
<a href="{ROUTE}.json" download>Download JSON</a></div></header>
<section class="ct-section"><h2>In Central, different lists won the two offices</h2>
<p>Ricardo Estigarribia won the governorship for Concertación Nacional with 343,049 votes, while the Colorado Party won 11 of 21 board seats. In Concepción, the governor's race was decided by just 42 votes.</p>
<a href="#pry-department-11">See Central’s results</a> · <a href="#pry-department-1">See Concepción’s results</a></section>
<section class="ct-section"><h2>Results by department</h2>{''.join(panels)}</section>
<section class="ct-section"><h2>Sources and counting notes</h2>
<p>Vote shares use valid list votes by office; ballots cast also include blank and invalid ballots. The
board figures count elected regular seats, not alternates. Capital and overseas voters are not included in
departmental contests. Registered turnout is not shown here.</p>
<p>Detailed counts come from a pinned mirror derived from the <a href="{DATASET}">TSJE district data</a>.
We reconciled all 17 boards to the elected roster and recalculated seat allocations. We independently
matched every list vote and ballot total for Central, Concepción, San Pedro and Cordillera to the signed TSJE return.
For 2018, list votes and ballot categories match the signed TSJE tables for all 17 departments, except that the San Pedro board list 1 row is absent from the scan and is confirmed by the TSJE yearbook. The yearbook's valid-vote figure includes blank ballots; this page reports list votes separately from blanks.</p>
<ul><li><a href="{MIRROR}">Pinned district results and elected rosters</a></li>
<li><a href="{SIGNED_RETURN}">TSJE’s signed 2023 decision and tallies</a></li><li><a href="{SIGNED_2018['source']}">Archived TSJE 2018 signed decision and tallies</a></li><li><a href="{SIGNED_2018['supplemental_source']['url']}#page=88">TSJE 2018 yearbook: San Pedro</a></li></ul></section></div>'''


def build_paraguay(target, page_shell, views, assets):
    rows = load()
    base = target / ROUTE.lstrip('/')
    base.parent.mkdir(exist_ok=True)
    base.with_suffix('.html').write_text(page_shell('Paraguay departmental elections',
        'Compare governors and departmental boards throughout Paraguay in 2018 and 2023.', ROUTE,
        page(rows, views), '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets), encoding='utf-8')
    base.with_suffix('.json').write_text(json.dumps({'source_type': 'TSJE-derived pinned district mirror',
        'source': MIRROR, 'signed_reference': SIGNED_RETURN, 'signed_reference_2018': SIGNED_2018['source'], 'supplemental_reference_2018': SIGNED_2018['supplemental_source']['url'], 'contests': rows}, ensure_ascii=False) + '\n', encoding='utf-8')
    cols = ('date', 'department_id', 'department', 'office', 'elected_governor', 'valid', 'blank', 'invalid', 'cast', 'signed_control_url', 'supplemental_source_url')
    with base.with_suffix('.csv').open('w', newline='', encoding='utf-8') as out:
        writer = csv.writer(out)
        writer.writerow([*cols, 'list_id', 'list_number', 'list_name', 'list_votes', 'seats'])
        for row in rows:
            for slate in row['lists']:
                writer.writerow([*(row[k] for k in cols), *(slate[k] for k in ('id', 'number', 'name', 'votes', 'seats'))])

