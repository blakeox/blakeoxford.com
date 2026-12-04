"""Guyana's directly elected Regional Democratic Councils, separate from the national ballot."""
from collections import Counter
from fractions import Fraction
from html import escape
from pathlib import Path
import csv
import json

ROUTE = '/countries/guy/regional-councils'
GECOM = 'https://www.gecom.org.gy/public/assets/docs/results/'
RECOUNT = GECOM + '2020%20-%20General%20and%20Regional%20Elections/Tabulation-Regional-2020.pdf'
OAS = 'https://scm.oas.org/pdfs/2021/CP45286ECP.pdf'
ALLOCATIONS = (GECOM + '2025%20-%20General%20and%20Regional%20Elections/Regional%20Elections/'
               'RE-Seat-Allocations-Regional-Democratic-Councils.pdf')
BOX_REPORTS = ALLOCATIONS.rsplit('/', 1)[0] + '/Box-by-Box%20Results/RE_2025_Region'
ARCHIVE_2025 = 'https://www.gecom.org.gy/public/home/results/gre2025'
SOURCES = {'2020': RECOUNT, '2025': ALLOCATIONS, '2020_seats_and_electors': OAS,
           '2025_box_tabulations': ARCHIVE_2025}
DATES = {2020: '2020-03-02', 2025: '2025-09-01'}
REGION_SIZES = (15, 17, 27, 35, 18, 30, 15, 15, 15, 18)
CONTROLS = {
    2020: (459155, {'APNU+AFC': 93, 'CG': 1, 'LJP': 2, 'PPP/C': 109}),
    2025: (437260, {'APNU': 28, 'AFC': 1, 'FGM': 2, 'PPP/C': 112, 'WIN': 62}),
}


def load_results():
    regions = json.loads(Path(__file__).with_name('guyana-regional.json').read_text())
    if [region['id'] for region in regions] != list(range(1, 11)):
        raise ValueError('Guyana must cover Regions 1–10')
    national = Counter()
    seats = {year: Counter() for year in DATES}
    for region, size in zip(regions, REGION_SIZES):
        if [r['year'] for r in region['results']] != list(DATES):
            raise ValueError('Each Guyana region needs both cycles')
        for result in region['results']:
            year, valid, rows = result['year'], result['valid'], result['lists']
            if (len({row[0] for row in rows}) != len(rows) or any(v <= 0 or s < 0 for _, v, s in rows)
                    or sum(v for _, v, _ in rows) != valid or sum(s for _, _, s in rows) != size):
                raise ValueError(f'Invalid Guyana returns for Region {region["id"]}, {year}')
            quotas = {label: Fraction(v * size, valid) for label, v, _ in rows}
            whole = {label: int(q) for label, q in quotas.items()}
            order = sorted(whole, key=lambda label: quotas[label] - whole[label], reverse=True)
            remaining = size - sum(whole.values())
            if 0 < remaining < len(order):
                a, b = order[remaining - 1:remaining + 1]
                if quotas[a] - whole[a] == quotas[b] - whole[b]:
                    raise ValueError('Guyana seat allocation requires a verified tie decision')
            if any(s != whole[label] + (label in order[:remaining]) for label, _, s in rows):
                raise ValueError(f'Guyana seat allocation mismatch in Region {region["id"]}, {year}')
            cast, eligible, rejected = (result[key] for key in ('cast', 'eligible', 'rejected'))
            if year == 2025 and region['id'] in (4, 5):
                if any(value is not None for value in (cast, eligible, rejected)):
                    raise ValueError('Pre-recount box totals are not final')
                result['turnout_source'] = None
            else:
                if not all(type(value) is int and value >= 0 for value in (cast, eligible, rejected)):
                    raise ValueError('Missing regional ballot denominator')
                if not (cast == valid + rejected and cast <= eligible):
                    raise ValueError('Regional ballot counts do not reconcile')
                result['turnout_source'] = OAS if year == 2020 else f'{BOX_REPORTS}{region["id"]:02d}.pdf'
            result['date'] = DATES[year]
            national[year] += valid
            seats[year].update({label: s for label, _, s in rows})
    if sum(r['results'][0]['cast'] for r in regions) != 464551 or sum(r['results'][0]['eligible'] for r in regions) != 660998:
        raise ValueError('2020 regional turnout differs from published totals')
    for year, (valid, by_list) in CONTROLS.items():
        if national[year] != valid or +seats[year] != by_list:
            raise ValueError(f'{year} regional vote or seat totals differ from published controls')
    return regions


def leaders(result):
    highest = max(s for _, _, s in result['lists'])
    return ' and '.join(label for label, _, s in result['lists'] if s == highest) + f' ({highest})'


def result_card(result):
    year = result['year']
    cast, eligible = result['cast'], result['eligible']
    turnout = (f' · {cast / eligible:.1%} turnout ({cast:,} of {eligible:,} eligible)'
               if cast is not None and eligible is not None else ' · Turnout not shown')
    rows = ''.join(
        f'<tr><th scope="row">{escape(label)}</th><td>{v:,}</td><td>{v / result["valid"]:.1%}</td><td>{s}</td></tr>'
        for label, v, s in sorted(result['lists'], key=lambda row: -row[1])
    )
    return (f'<div><h3>{year}</h3><p>{result["valid"]:,} valid votes{turnout}</p>'
            f'<table class="ct-results-table" aria-label="{year} party list results"><thead><tr>'
            '<th scope="col">List</th><th scope="col">Votes</th><th scope="col">Share</th><th scope="col">Seats</th>'
            f'</tr></thead><tbody>{rows}</tbody></table></div>')


def content(regions, views):
    summaries = ''.join(
        f'<tr><th scope="row"><a href="#region-{r["id"]}-results">{r["id"]}. {escape(r["name"])}</a></th>'
        f'<td>{escape(leaders(r["results"][0]))}</td><td>{escape(leaders(r["results"][1]))}</td></tr>'
        for r in regions
    )
    details = ''.join(
        f'<details id="region-{r["id"]}"><summary>{r["id"]}. {escape(r["name"])}</summary>'
        f'<div class="ct-rdc-split" id="region-{r["id"]}-results">{"".join(map(result_card, r["results"]))}</div></details>'
        for r in regions
    )
    return f'''<div class="ct-page ct-rdc">
<nav class="ct-breadcrumb" aria-label="Breadcrumb"><a href="/countries">All countries</a>
<span aria-hidden="true">›</span><a href="/countries/guy">Guyana</a>
<span aria-hidden="true">›</span><span aria-current="page">Regional councils</span></nav>
<header class="ct-hero"><p class="eyebrow">Guyana · Subnational elections</p>
<h1>Regional Democratic Councils</h1>
<p class="sub">Compare votes and seats for all 10 elected regional councils in 2020 and 2025.</p>
{views}<div class="ct-actions"><a class="ct-primary" href="{ROUTE}.csv" download>Download CSV</a>
<a href="{ROUTE}.json" download>Download JSON</a></div></header>
<section class="ct-section" aria-labelledby="rdc-overview">
<h2 id="rdc-overview">Who led on seats?</h2>
<p>The PPP/C led on seats in seven regions in 2025 and tied with WIN in Region 8.
In Region 4, it won 17 of 35 seats, one short of a majority, after APNU+AFC had won 20 in 2020.</p>
<table class="ct-results-table"><caption>Largest party list by council seats, including ties</caption>
<thead><tr><th scope="col">Region</th><th scope="col">2020</th><th scope="col">2025</th></tr></thead>
<tbody>{summaries}</tbody></table></section>
<section class="ct-section" aria-labelledby="rdc-detail"><h2 id="rdc-detail">Results by region</h2>
<p>Open a region to see each party list. Lists that did not appear on a ballot are omitted, not counted as zero.</p>{details}</section>
<section class="ct-section" aria-labelledby="rdc-sources"><h2 id="rdc-sources">Sources and notes</h2>
<p>The regional vote is a separate ballot from the national election. The councils elect their own chairs;
a seat lead does not identify the chair. APNU and AFC ran together in 2020 and separately in 2025.
2025 turnout is shown where the box tabulation matches the final list counts. Regions 4 and 5
use final list votes but omit turnout because their separate box tabulations show pre-recount numbers.</p>
<ul><li><a href="{RECOUNT}">GECOM: 2020 regional recount tabulation</a></li>
<li><a href="{OAS}#page=25">OAS: 2020 electors and council seats (tables 1 and 7)</a></li>
<li><a href="{ALLOCATIONS}">GECOM: 2025 regional council seat allocations</a></li>
<li><a href="{ARCHIVE_2025}">GECOM: 2025 box tabulations and gazetted results</a></li></ul></section></div>'''


def build_guyana_regional(target, page_shell, views, assets):
    regions = load_results()
    folder = target / 'countries/guy'
    folder.mkdir(parents=True, exist_ok=True)
    base = folder / 'regional-councils'
    base.with_suffix('.html').write_text(page_shell('Guyana regional council elections',
        'Votes and seats for Guyana’s elected regional councils in 2020 and 2025.', ROUTE,
        content(regions, views), '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets), encoding='utf-8')
    base.with_suffix('.json').write_text(json.dumps({'sources': SOURCES, 'regions': regions},
        ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with base.with_suffix('.csv').open('w', newline='', encoding='utf-8') as output:
        writer = csv.writer(output)
        writer.writerow(['region_id', 'region', 'election_date', 'party_list', 'votes', 'seats',
                         'valid_votes', 'rejected_ballots', 'ballots_cast', 'eligible', 'vote_source', 'turnout_source'])
        for region in regions:
            for row in region['results']:
                for label, votes, seats in row['lists']:
                    writer.writerow([region['id'], region['name'], row['date'], label, votes, seats,
                                     row['valid'], row['rejected'], row['cast'], row['eligible'], SOURCES[str(row['year'])], row['turnout_source']])
