"""A separate results view for Santa Fe's pooled-vote 2003 election."""
import csv
from html import escape
import json
from pathlib import Path

from governors import pct

DATA = Path(__file__).with_name('santa-fe-2003.json')
ROUTE = '/countries/arg/santa-fe-governors-2003'


def build_santa_fe_2003(page, shell, nav, assets, department_name):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    province, lemas, tickets = (data[k] for k in ('province', 'lemas', 'tickets'))
    (page / 'santa-fe-governors-2003.json').write_text(DATA.read_text(encoding='utf-8'), encoding='utf-8')
    with (page / 'santa-fe-governors-2003.csv').open('w', encoding='utf-8', newline='') as f:
        out = csv.writer(f)
        out.writerow(('date', 'scope', 'area', 'basis', 'lema_code', 'lema_label', 'ticket_id',
                      'governor_roster_name', 'votes', 'source'))
        areas = [('Province', 'Santa Fe', province)]
        areas += [('Department', department_name(key), row) for key, row in data['departments'].items()]
        for scope, area, row in areas:
            def emit(basis, count, lema='', ticket=''):
                out.writerow((data['date'], scope, area, basis, lema, lemas.get(lema, ''), ticket,
                              tickets[ticket]['governor'] if ticket else '', count, data['sources']['resu2003.ods']['url']))
            for k, v in row['lema_votes'].items():
                emit('pooled_lema', v, k)
            for k, v in row['ticket_votes'].items():
                emit('direct_ticket', v, tickets[k]['lema'], k)
            for k, v in row['unattributed_lema_votes'].items():
                emit('no_ticket_in_roster', v, k)
            for k in ('blank','annulled'):
                emit(k, row[k])

    def table(caption, rows, denominator, group_label):
        ordered = sorted(rows, key=lambda item: -item[1])
        body = ''.join(f'<tr><th scope="row">{escape(name)}</th><td>{votes:,}</td>'
                       f'<td>{pct(votes, denominator)}</td></tr>' for name, votes in ordered)
        return (f'<div class="ct-table-wrap ct-table" role="region" tabindex="0" aria-label="{escape(caption)}">'
                f'<table><caption>{escape(caption)}</caption><thead><tr><th scope="col">{group_label}</th>'
                f'<th scope="col">Votes</th><th scope="col">Share of affirmative votes</th>'
                f'</tr></thead><tbody>{body}</tbody></table></div>')

    def pooled(row, area):
        return table(f'{area}: pooled party votes', [(lemas[k], v) for k, v in row['lema_votes'].items()],
                     row['affirmative'], 'Party grouping (lema)')

    departments = []
    for key, row in data['departments'].items():
        name = department_name(key)
        anchor = key.lower().replace(' ', '-')
        departments.append(f'<details class="gov-state" id="{anchor}"><summary><strong>{escape(name)}</strong>'
                           f'</summary>{pooled(row, name)}</details>')
    province_ticket_rows = [(f'{tickets[k]["governor"]} · {lemas[tickets[k]["lema"]]}', v)
                            for k, v in province['ticket_votes'].items()]
    sources = ' · '.join(f'<a href="{escape(data["sources"][file]["url"], quote=True)}">{label}</a>'
                         for file, label in (('resu2003.ods', 'Definitive tally'), ('cand2003.ods', 'Candidate roster'),
                                             ('gana2003.ods', 'Elected roster')))
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Argentina · Santa Fe · Historical system</p>
<h1>Santa Fe governor election, 2003</h1>
<p class="sub">Jorge Obeid and María Eugenia Bielsa were elected. Hermes Binner and Miguel Ángel Paulón led in direct ticket votes.</p>
{nav}<p><a href="/countries/arg/santa-fe-governors">Compare the later governor elections</a></p></header>
<section class="ct-section"><h2>Why the most-voted ticket did not win</h2>
<p>Under the <a href="{escape(data['law'], quote=True)}">Ley de Lemas</a>, votes pooled by party grouping (lema).
Partido Justicialista won the pooled count, 721,394 to 639,440 for Partido Socialista.
Obeid led the winning grouping with 345,744 direct votes; Binner led all tickets with 600,249.</p>
<p>{province['cast']:,} ballots cast · {province['affirmative']:,} affirmative · {province['blank']:,} blank
· {province['annulled']:,} annulled.</p>{pooled(province, 'Santa Fe province')}
{table('Direct votes by ticket', province_ticket_rows, province['affirmative'], 'Ticket head and grouping')}
<p>There are 2,173 votes counted in party totals that the published candidate roster does not associate with a ticket; Atlas leaves them unassigned.</p>
</section><section class="ct-section"><h2>Pooled results by department</h2>
<p>These show where each party grouping received votes, not separate governor races.</p>{''.join(departments)}
<p><a href="{ROUTE}.csv" download>Download 2003 CSV</a> · <a href="{ROUTE}.json">Data and sources (JSON)</a></p></section>
<section class="ct-section"><h2>Sources and definitions</h2><p>{sources}.</p>
<p>The CSV labels pooled votes and direct ticket votes separately. They overlap; never add them together.
The <a href="{escape(data['law_amendment'], quote=True)}">2002 amendment, Law 12,079</a>, required combining sublists that nominated the same ticket within a party grouping.
Percentages use affirmative votes. A verified registration denominator is unavailable.</p>
<p>The <a href="{escape(data['yearbook'], quote=True)}">provincial yearbook</a> differs from the Tribunal workbook by
one Partido Demócrata Progresista vote in Belgrano, and one ballot province-wide. Atlas uses the Tribunal workbook consistently.</p></section></div>'''
    (page / 'santa-fe-governors-2003.html').write_text(shell('Santa Fe governor election, 2003',
         'Official pooled party and direct ticket votes under Santa Fe’s Ley de Lemas, with 19 departments.',
         ROUTE, body, assets), encoding='utf-8')
