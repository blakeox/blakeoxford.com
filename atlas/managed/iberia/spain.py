"""Spain's certified 2023 Congress seat allocation by constituency."""
from collections import Counter
import csv
from html import escape
import json
from pathlib import Path

HERE = Path(__file__).parent
EXPECTED = {'PP': 137, 'PSOE': 102, 'VOX': 33, 'SUMAR': 31, 'PSC': 19,
            'ERC': 7, 'JUNTS': 7, 'EH Bildu': 6, 'EAJ-PNV': 5, 'BNG': 1, 'CCa': 1, 'UPN': 1}


def load_data():
    data = json.loads((HERE / 'sources/spain-2023-constituencies.json').read_text(encoding='utf-8'))
    areas = data['constituencies']
    if data['date'] != '2023-07-23' or len(areas) != 52 or len({a['name'] for a in areas}) != 52:
        raise ValueError('Unexpected Spanish election or constituencies')
    counts = Counter()
    for area in areas:
        if not area['name'] or type(area['seat_total']) is not int or area['seat_total'] < 1:
            raise ValueError('Invalid Spanish constituency')
        if len({name for name, _ in area['seats']}) != len(area['seats']):
            raise ValueError('Duplicate constituency list')
        for name, seats in area['seats']:
            if name not in EXPECTED or type(seats) is not int or seats < 1:
                raise ValueError('Invalid Spanish seat allocation')
            counts[name] += seats
        if sum(n for _, n in area['seats']) != area['seat_total']:
            raise ValueError('Spanish constituency seats do not reconcile')
    if sum(a['seat_total'] for a in areas) != 350 or counts != EXPECTED:
        raise ValueError('Spanish national seat allocation does not reconcile')
    return data


def build_spain(folder, page_shell, nav, assets):
    data = load_data()
    target = folder / 'esp'
    target.mkdir(exist_ok=True)
    (target / 'constituencies.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (target / 'constituencies.csv').open('w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['election_date', 'constituency', 'constituency_seats', 'list', 'seats', 'source'])
        for area in data['constituencies']:
            for label, seats in area['seats']:
                writer.writerow([data['date'], area['name'], area['seat_total'], label, seats, data['source']])
    links = ''.join(f'<li><a href="#area-{i}">{escape(a["name"])}</a></li>' for i, a in enumerate(data['constituencies'], 1))
    cards = []
    for i, area in enumerate(data['constituencies'], 1):
        rows = ''.join(f'<tr><th scope="row">{escape(label)}</th><td>{seats}</td></tr>'
                       for label, seats in sorted(area['seats'], key=lambda x: (-x[1], x[0])))
        cards.append(f'<section class="panel ib-entry prt-district" id="area-{i}"><h2>{escape(area["name"])}</h2>'
                     f'<p>{area["seat_total"]} seats</p><div class="prt-result"><div class="prt-scroll"><table>'
                     f'<caption>Seats won in {escape(area["name"])} in 2023</caption>'
                     '<thead><tr><th scope="col">List</th><th scope="col">Seats</th></tr></thead>'
                     f'<tbody>{rows}</tbody></table></div></div></section>')
    body = f'''<div class="ib-page">{nav}
<header class="ib-intro"><p class="eyebrow">Spain · Outside Latin America totals</p><h1>2023 constituency seats</h1>
<p class="sub">Explore the certified Congress of Deputies seat allocation in all 52 constituencies.</p></header>
<nav class="ib-nav" aria-label="Spain results"><a href="/iberia/esp">Spain profile</a><a href="/iberia/esp/compare">Compare national seats</a><a href="/coverage">Coverage</a><a href="#sources">Sources and scope</a></nav>
<section><h2>Choose a constituency</h2><p>Select a constituency to see which lists won seats.</p><ul class="prt-menu">{links}</ul></section>
{''.join(cards)}
<section class="panel ib-entry" id="sources"><h2>Sources and scope</h2>
<p>The <a href="{escape(data['source'], quote=True)}">Central Electoral Board’s certified 2023 results</a> include the overseas vote. This page shows seats awarded to lists, not all competing lists or vote shares. PSOE and PSC are separate lists in the source.</p>
<p>These are 2023 results, not results of the later 2026 election. They describe constituencies as reported for that election and do not imply boundaries are unchanged in other years.</p>
<p><a href="/iberia/esp/constituencies.json">Download JSON</a> · <a href="/iberia/esp/constituencies.csv">Download CSV</a></p></section></div>'''
    (target / 'constituencies.html').write_text(page_shell('Spain 2023 constituency seats · Election Atlas', 'Explore certified 2023 Spanish Congress seats by constituency.', '/iberia/esp/constituencies', body, assets + '<link rel="stylesheet" href="/portugal-constituencies-v1.css">'), encoding='utf-8')
