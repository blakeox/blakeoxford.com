"""Generate Chile presidential runoff comparisons and open data."""
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).with_name('chile-runoffs.json')
ROUTE = '/countries/chl/runoffs'


def pct(numerator, denominator):
    return f'{100 * numerator / denominator:.2f}%' if denominator else 'Not available'


def rows(data, key):
    output = []
    for cycle in data['cycles']:
        area = cycle['areas'].get(key)
        if area is None:
            continue
        other, kast, null, blank, cast, registered = area['totals']
        valid = other + kast
        output.append(f'<tr><th scope="row">{cycle["date"][:4]}</th>'
                      f'<td>José Antonio Kast: {pct(kast, valid)} ({kast:,})<br>'
                      f'{escape(cycle["opponent"])}: {pct(other, valid)} ({other:,})</td>'
                      f'<td>{pct(cast, registered)}<br>{cast:,} / {registered:,}</td>'
                      f'<td>{blank:,} blank<br>{null:,} null</td></tr>')
    return ''.join(output)


def table(data, key, name):
    return (f'<div class="ct-table-wrap ct-table" tabindex="0" role="region" aria-label="{escape(name)} runoff results">'
            f'<table><caption>{escape(name)}</caption><thead><tr><th scope="col">Year</th>'
            '<th scope="col">Candidate share and votes</th><th scope="col">Turnout and ballots / registered</th>'
            '<th scope="col">Other ballots</th></tr></thead><tbody>'
            + rows(data, key) + '</tbody></table></div>')


def build_chile_runoffs(target, shell, nav, assets):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    area_index = {}
    for cycle in data['cycles']:
        area_index.update(cycle['areas'])
    page = target / 'countries/chl'
    page.mkdir(parents=True, exist_ok=True)
    (page / 'runoffs.json').write_bytes(DATA.read_bytes())
    with (page / 'runoffs.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(['date', 'domestic_voting_rule', 'geography_id', 'level', 'area',
                         'workbook_region_id', 'workbook_province_id', 'opponent_name', *data['fields']])
        for cycle in data['cycles']:
            for key, area in cycle['areas'].items():
                writer.writerow([cycle['date'], cycle['rule'], key, area['level'], area['name'],
                                 area.get('region', ''), area.get('province', ''), cycle['opponent'], *area['totals']])
    sections = []
    for region, info in ((k, v) for k, v in area_index.items() if v['level'] == 'region'):
        provinces = []
        for province, place in ((k, v) for k, v in area_index.items()
                                if v['level'] == 'province' and v['region'] == info['region']):
            communes = sorted(((k, v) for k, v in area_index.items()
                               if v['level'] == 'commune' and v['province'] == place['province']),
                              key=lambda item: item[1]['name'])
            detail = ''.join(f'<details id="{key}"><summary>{escape(area["name"])}</summary>'
                             f'{table(data, key, area["name"])}</details>' for key, area in communes)
            provinces.append(f'<details id="{province}"><summary>{escape(place["name"])}</summary>'
                             f'{table(data, province, place["name"])}{detail}</details>')
        sections.append((info['region'], f'<details class="gov-state" id="{region}">'
                         f'<summary><strong>{escape(info["name"])}</strong></summary>'
                         f'<section>{table(data, region, info["name"])}{"".join(provinces)}</section></details>'))
    sources = ' · '.join(f'<a href="{escape(c["source"], quote=True)}">{c["date"][:4]} workbook</a>'
                         for c in data['cycles'])
    natales = area_index['c756']
    body = f'''<div class="ct-page"><header class="ct-hero">
<p class="eyebrow">Chile · Presidential elections</p><h1>Presidential runoffs, 2021 and 2025</h1>
<p class="sub">Explore definitive results from Chile’s national total down to regions, provinces and communes.</p>{nav}</header>
<section class="ct-section"><h2>National results</h2>{table(data, 'national', 'National total, including votes abroad')}
<p><a href="{ROUTE}.csv" download>Download results CSV</a> · <a href="{ROUTE}.json">View data and provenance JSON</a></p>
</section>
<section class="ct-section"><h2>Spotlight: Natales, Magallanes</h2>{table(data, 'c756', natales['name'])}
<p>Voting was voluntary in 2021 and compulsory within Chile in 2025. These are aggregate results under different voting rules, not evidence of how individual voters switched.</p></section>
<section class="ct-section"><h2>Explore regions, provinces and communes</h2>
<p>Open a region, then select a province and commune. These are presidential votes grouped geographically, not regional or municipal office results.</p>
{''.join(content for _, content in sorted(sections))}</section>
<section class="ct-section"><h2>Voting abroad</h2>{table(data, 'abroad', 'Overseas vote')}</section>
<section class="ct-section"><h2>Sources and definitions</h2>
<p><a href="{data["sourceIndex"]}">Tribunal Calificador de Elecciones</a>: {sources}.</p>
<p>Candidate share divides candidate votes by the two candidates’ valid votes. Turnout divides all ballots cast (including blank and null) by registered electors. Attendance and census population are different measures. Region, province and commune IDs in the downloads are the workbook’s identifiers, not census CUT codes. A missing year means that geography did not appear in that workbook.</p></section></div>'''
    (page / 'runoffs.html').write_text(shell('Chile presidential runoffs, 2021 and 2025',
        'Definitive presidential runoff results across Chile, down to the commune.', ROUTE, body,
        assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/governors-v1.css">'), encoding='utf-8')
