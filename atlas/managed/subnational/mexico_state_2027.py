"""Scheduled Mexico state offices, distinct from federal seats or results."""
import csv
from html import escape
import json
from pathlib import Path

ROUTE = '/countries/mex/state-contests-2027'
DATE = '2027-06-06'
ORIGIN = 'https://portal.ine.mx'
INE = ORIGIN + '/voto-y-elecciones/elecciones-2027/'
REPORT = ('https://repositoriodocumental.ine.mx/xmlui/bitstream/handle/123456789/191024/'
          'Segundo-Informe-Plan-Integral-PEC-26-27-CVOPL.pdf#page=5')
CALENDAR = ORIGIN + '/voto-y-elecciones/calendario-electoral/'
OFFICES = ('governorships', 'relative_majority_seats', 'proportional_representation_seats')


def payload():
    with Path(__file__).with_name('mexico-state-2027.csv').open(encoding='utf-8', newline='') as source:
        rows = [{'entity_id': int(r['entity_id']), 'entity': r['entity'],
                 **{key: int(r[key]) for key in OFFICES}, 'source_url': ORIGIN + r['ine_path']}
                for r in csv.DictReader(source)]
    totals = {'entities': len(rows), 'legislatures': sum(sum(r[key] for key in OFFICES[1:]) > 0 for r in rows),
              **{key: sum(r[key] for r in rows) for key in OFFICES}}
    return {'country_code': 'MEX', 'polling_date': DATE, 'status': 'scheduled',
            'scope': 'state_governorships_and_state_legislatures', 'entity_id_system': 'INE federal entity code',
            'totals': totals, 'sources': {'state_cards': INE, 'coordination_report': REPORT, 'calendar': CALENDAR},
            'entities': rows}


def build_mexico_state_2027(target, shell, nav, assets):
    data = payload()
    folder = target / 'countries' / 'mex'
    folder.mkdir(parents=True, exist_ok=True)
    stem = 'state-contests-2027'
    (folder / f'{stem}.json').write_text(json.dumps(data, ensure_ascii=False) + '\n', encoding='utf-8')
    with (folder / f'{stem}.csv').open('w', encoding='utf-8', newline='') as dest:
        writer = csv.DictWriter(dest, fieldnames=('polling_date', 'status', 'entity_id', 'entity', *OFFICES, 'source_url'))
        writer.writeheader()
        for row in data['entities']:
            writer.writerow({'polling_date': DATE, 'status': 'scheduled', **row})

    stats = data['totals']
    total_seats = sum(stats[key] for key in OFFICES[1:])
    table = []
    for row in data['entities']:
        mr, rp = (row[key] for key in OFFICES[1:])
        gov = 'Scheduled' if row['governorships'] else 'Not scheduled'
        entity, source = escape(row['entity']), escape(row['source_url'], quote=True)
        table.append(f'<tr id="state-{row["entity_id"]}"><th scope="row"><a href="{source}">{entity}</a></th>'
                     f'<td>{gov}</td><td>{mr}</td><td>{rp}</td><td>{mr + rp}</td></tr>')
    heading = 'Mexico 2027 state contests'
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Mexico · Official schedule</p>
<h1>{heading}</h1><p class="sub"><time datetime="{DATE}">June 6, 2027</time> · Offices scheduled, not election results.</p>{nav}
<p><a href="/upcoming#mex-legislative-local">Back to the election calendar</a></p></header>
<section class="ct-section"><h2>State offices on the ballot</h2>
<p><strong>{stats['governorships']} governorships</strong> · <strong>{stats['legislatures']} legislatures</strong> ·
<strong>{total_seats:,} local legislative seats</strong></p>
<p>The separate federal election covers 500 Chamber of Deputies seats (300 district, 200 proportional). There is no presidential election.
Municipal and auxiliary offices are not counted here.</p>
<p><a href="{ROUTE}.csv" download>Download CSV</a> · <a href="{ROUTE}.json">Data and sources (JSON)</a></p>
<div class="ct-table-wrap ct-table" role="region" tabindex="0" aria-label="Scheduled state offices by entity">
<table><caption>Scheduled offices across all {stats['entities']} federal entities</caption>
<thead><tr><th scope="col">Entity (INE source)</th><th scope="col">Governor</th><th scope="col">District seats (MR)</th>
<th scope="col">Proportional seats (RP)</th><th scope="col">Total local seats</th></tr></thead>
<tbody>{''.join(table)}</tbody>
<tfoot><tr><th scope="row">Total</th><td>{stats['governorships']}</td><td>{stats['relative_majority_seats']}</td>
<td>{stats['proportional_representation_seats']}</td><td>{total_seats:,}</td></tr></tfoot></table></div>
<p>Coahuila has no state legislature election in this cycle; that does not mean there are no local elections.
Ciudad de México elects its legislature, not its head of government.</p></section>
<section class="ct-section"><h2>Sources and definitions</h2>
<p><a href="{INE}">INE state cards</a> · <a href="{REPORT}">Coordination report, pages 5–8</a> ·
<a href="{CALENDAR}">Official calendar</a>. Dates and office counts can change.</p>
<p>MR means relative majority (district seats); RP means proportional representation. Zero means no seats
of that type are scheduled, not that the legislature has no seats.</p></section></div>'''
    (folder / f'{stem}.html').write_text(shell(heading, 'Scheduled governor and legislative elections across Mexico in 2027.',
        ROUTE, body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css">'), encoding='utf-8')
