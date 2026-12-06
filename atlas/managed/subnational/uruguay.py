"""Publish official party totals for Uruguay's two departmental offices."""
import csv
import json
from collections import Counter
from html import escape
from pathlib import Path


ROUTE = '/countries/ury/departments'
DATA = Path(__file__).with_suffix('.json')
YEARS = ('2020', '2025')


def ordered(counts):
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def leader(cycle):
    return ordered(cycle['executiveVotes'])[0][0]


def number(value):
    return f'{value:,}'


def table(headers, rows, caption):
    head = ''.join(f'<th scope="col">{escape(text)}</th>' for text in headers)
    body = ''.join('<tr><th scope="row">' + row[0] + '</th>'
                   + ''.join(f'<td>{value}</td>' for value in row[1:]) + '</tr>' for row in rows)
    return (f'<div class="ct-table-wrap" tabindex="0" role="region" aria-label="{escape(caption)}">'
            f'<table><caption class="ur-dept-caption">{escape(caption)}</caption><thead><tr>{head}'
            f'</tr></thead><tbody>{body}</tbody></table></div>')


def validate(data):
    departments = data['departments']
    if data['dates'] != ['2020-09-27', '2025-05-11']:
        raise ValueError('Unexpected departmental election dates')
    if len(departments) != 19 or len({r['name'] for r in departments}) != 19:
        raise ValueError('Expected exactly 19 unique departments')
    for department in departments:
        if len(department['cycles']) != 2:
            raise ValueError(f'Missing cycle: {department["name"]}')
        for cycle in department['cycles']:
            counts, seats = cycle['executiveVotes'], cycle['boardSeats']
            if not counts or any(type(v) is not int or v <= 0 for v in (*counts.values(), *seats.values())):
                raise ValueError(f'Invalid vote or seat count: {department["name"]}')
            if not (sum(counts.values()) == cycle['valid'] <= cycle['cast'] <= cycle['eligible']):
                raise ValueError(f'Ballot totals do not reconcile: {department["name"]}')
            if sum(seats.values()) != 31 or not seats.keys() <= counts.keys():
                raise ValueError(f'Board seats do not reconcile: {department["name"]}')
    return departments


def board_summary(departments):
    rows = []
    for i, year in enumerate(YEARS):
        seats = Counter()
        labels = Counter()
        for dept in departments:
            seats.update(dept['cycles'][i]['boardSeats'])
            labels.update([leader(dept['cycles'][i])])
        for label, count in ordered(seats):
            rows.append((escape(label), year, number(labels[label]), number(count)))
    return table(('Ballot label', 'Year', 'Executives won', 'Board seats'), rows,
                 'Departmental executive wins and board seats across all 19 departments')


def department_detail(index, row):
    sections = []
    for year, cycle in zip(YEARS, row['cycles'], strict=True):
        names = cycle['executiveVotes']
        votes = table(('Ballot label', 'Executive votes', 'Share of valid votes'),
                      [(escape(label), number(value), f'{100 * value / cycle["valid"]:.2f}%')
                       for label, value in ordered(names)], f'{row["name"]} · {year} executive')
        seats = table(('Ballot label', 'Board seats'),
                      [(escape(label), number(value)) for label, value in ordered(cycle['boardSeats'])],
                      f'{row["name"]} · {year} board')
        turnout = 100 * cycle['cast'] / cycle['eligible']
        sections.append(f'<section><h3>{year}</h3><p><strong>Turnout: {turnout:.2f}%</strong> · '
                        f'{number(cycle["cast"])} ballots cast / {number(cycle["eligible"])} eligible</p>'
                        f'<p>{number(cycle["valid"])} valid executive votes</p>{votes}{seats}</section>')
    return (f'<details id="dept-{index}" class="ct-data"><summary>{escape(row["name"])}</summary>'
            f'<div class="ur-dept-cycles">{"".join(sections)}</div></details>')


def build_uruguay_departments(target, page_shell, country_views, country_view_assets):
    data = json.loads(DATA.read_text())
    departments = validate(data)
    coverage = []
    details = []
    for i, dept in enumerate(departments):
        labels = [leader(cycle) for cycle in dept['cycles']]
        coverage.append((escape(dept['name']), *map(escape, labels),
                         'Changed' if labels[0] != labels[1] else 'Unchanged'))
        details.append(department_detail(i, dept))
    source_list = ''.join(f'<li><a href="{escape(url, quote=True)}">{escape(label)}</a></li>'
                          for label, url in data['sources'])
    content = f'''
<div class="ct-page ur-dept">
<nav class="ct-breadcrumb" aria-label="Breadcrumb"><a href="/countries">Countries</a>
<span aria-hidden="true">›</span><a href="/countries/ury">Uruguay</a>
<span aria-hidden="true">›</span><span aria-current="page">Departments</span></nav>
<header class="ct-hero"><p class="eyebrow">Uruguay · Subnational elections</p>
<h1>Uruguay’s departmental elections</h1>
<p class="sub">Compare the elected executives and boards in all 19 departments in 2020 and 2025.</p>
{country_views('URY', 'Uruguay', 'departments', map_view=None)}
<div class="ct-actions"><a download href="{ROUTE}.csv">Download CSV</a>
<a download href="{ROUTE}.json">Download JSON</a><a href="#department-sources">Sources &amp; methods</a></div></header>
<section class="ct-section" aria-labelledby="dept-winners"><h2 id="dept-winners">Which ballot labels won?</h2>
<p>Three departments changed winning labels: Lavalleja and Río Negro went to Frente Amplio, while Salto went to Coalición Republicana.</p>
{table(('Department', '2020 winning label', '2025 winning label', 'Change'), coverage, 'Winning executive label by department')}
</section>
<section class="ct-section" aria-labelledby="dept-seats"><h2 id="dept-seats">Executive wins and board seats</h2>
<p>Each department elects one executive and a separate 31-seat board. These are totals across 19 boards, not seats in Congress.</p>
{board_summary(departments)}</section>
<section class="ct-section" aria-labelledby="dept-details"><h2 id="dept-details">Explore each department</h2>
<p>Open a department for the official executive party totals, turnout and board seats in both elections.</p>
{"".join(details)}</section>
<section class="ct-section" aria-labelledby="department-sources"><h2 id="department-sources">Sources &amp; methods</h2>
<p>Votes shown are for ballot labels (<i>lemas</i>), not individual candidates. Under Article 271 the most-voted candidate within the leading label wins the executive. The 2020 Partido Independiente label and 2025 Coalición Republicana label are kept separate as published.</p>
<p>Vote shares use valid executive votes; turnout uses all ballots cast divided by eligible voters. We do not assign the difference between valid and cast ballots to any unverified category. The 2020 board totals come from the official roster; 2025 seat allocations were checked against all 19 signed proclamations. For Soriano, the signed 2025 act controls where results differ from the statistical tables.</p>
<ul>{source_list}</ul></section></div>'''
    folder = target / 'countries' / 'ury'
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'departments.html').write_text(page_shell(
        'Uruguay departmental elections · Election Atlas',
        'Compare Uruguay’s 2020 and 2025 departmental elections across all 19 departments.',
        ROUTE, content, country_view_assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/uruguay-departments-v1.css">'))
    output = {**data, 'definitions': {'valid': 'Votes for executive ballot labels', 'cast': 'All ballots cast',
                                     'eligible': 'Eligible voters', 'boardSeats': 'Separate board seat allocation'},
              'coverage': 'Party-level totals, not individual candidate votes.'}
    (folder / 'departments.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    with (folder / 'departments.csv').open('w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['department', 'date', 'office', 'ballot_label', 'votes', 'seats', 'valid_executive_votes', 'cast', 'eligible'])
        for dept in departments:
            for date, cycle in zip(data['dates'], dept['cycles'], strict=True):
                for name, votes in ordered(cycle['executiveVotes']):
                    writer.writerow([dept['name'], date, 'executive', name, votes, '', cycle['valid'], cycle['cast'], cycle['eligible']])
                for name, seats in ordered(cycle['boardSeats']):
                    writer.writerow([dept['name'], date, 'board', name, '', seats, '', '', ''])
