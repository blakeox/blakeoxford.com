"""Render the Santa Fe provincial governor elections, not national results."""
import csv
from html import escape
import json
from pathlib import Path

from governors import pct
from subnational.santa_fe_2003 import build_santa_fe_2003

DATA = Path(__file__).with_name('santa-fe-governors.json')
ROUTE = '/countries/arg/santa-fe-governors'
TRIBUNAL = 'https://www.santafe.gov.ar/tribunalelectoral/wp-content/uploads/sites/84/'
CYCLES = {
    '2007': ('2007-09-02', 'Hermes Binner', '0501', None, TRIBUNAL + '2022/10/regr2007.ods',
             {'0501': 'Frente Progresista, Cívico y Social', '0500': 'Frente para la Victoria',
              '0003': 'Unión Cívica Radical', '0505': 'Jubilados y Jóvenes', '0022': 'Partido Humanista',
              '0014': 'Partido Obrero', '0038': 'Movimiento Socialista de los Trabajadores',
              '0172': 'Partido de Participación Popular', '0174': 'Frente de Agrupaciones Políticas Autoconvocadas',
              '0037': 'Movimiento por la Dignidad y la Independencia', '0036': 'Partido Autonomista'}),
    '2011': ('2011-07-24', 'Antonio Bonfatti', '9000', 2437901, TRIBUNAL + '2022/10/regr2011.ods',
             {'9000': 'Frente Progresista, Cívico y Social', '9006': 'Unión PRO Federal',
              '9001': 'Frente Santa Fe para Todos', '0014': 'Partido Obrero',
              '0704': 'Movimiento Independiente, Justicia y Dignidad', '0036': 'Partido Autonomista'}),
    '2015': ('2015-06-14', 'Miguel Lifschitz', '6', 2580882,
             TRIBUNAL + '2023/04/G000000.pdf#page=1',
             {'6': 'Frente Progresista Cívico y Social', '5': 'Unión PRO Federal',
              '4': 'Frente Justicialista para la Victoria', '8': 'Frente Renovador de la Esperanza',
              '1': 'Frente de Izquierda y de los Trabajadores'}),
    '2019': ('2019-06-16', 'Omar Perotti', '40', 2675157, TRIBUNAL + '2019/06/gobernador.pdf#page=1',
             {'40': 'Juntos', '16': 'Frente Progresista, Cívico y Social', '44': 'Cambiemos'}),
    '2023': ('2023-09-10', 'Maximiliano Pullaro', '102', 2813695, TRIBUNAL + '2023/09/G.pdf#page=1',
             {'102': 'Unidos para Cambiar Santa Fe', '83': 'Juntos Avancemos', '38': 'Viva la Libertad',
              '95': 'Frente de Izquierda y de Trabajadores – Unidad'}),
}
NAMES = {'CONSTITUCION': 'Constitución', 'GENERAL LOPEZ': 'General López',
         'SAN CRISTOBAL': 'San Cristóbal', 'SAN JERONIMO': 'San Jerónimo',
         'SAN MARTIN': 'San Martín',
         'LA CAPITAL': 'La Capital', 'LAS COLONIAS': 'Las Colonias', '9 DE JULIO': '9 de Julio'}


def department_name(key):
    return NAMES.get(key, key.title())


def build_santa_fe(target, shell, nav, assets):
    raw = json.loads(DATA.read_text(encoding='utf-8'))
    data = {'office': 'Provincial governor', 'province': 'Santa Fe', 'country': 'Argentina',
            'conventions': {'share_denominator': 'affirmative', 'valid_source_includes_blank': True,
                            'department_registered': None}, 'cycles': {}}
    for year, (date, elected, winner, registered, tally, lists) in CYCLES.items():
        data['cycles'][year] = {**raw[year], 'date': date, 'elected': elected, 'winning_list': winner,
                                'registered_province': registered, 'definitive_tally': tally, 'lists': lists,
                                'coverage': 'province_and_departments' if raw[year]['departments'] else 'province_only'}
    page = target / 'countries/arg'
    page.mkdir(parents=True, exist_ok=True)
    build_santa_fe_2003(page, shell, nav, assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/governors-v1.css">', department_name)
    (page / 'santa-fe-governors.json').write_text(json.dumps(data, ensure_ascii=False) + '\n', encoding='utf-8')
    with (page / 'santa-fe-governors.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(('date', 'scope', 'area', 'list_code', 'list_label', 'list_votes', 'affirmative',
                         'blank', 'valid_including_blank', 'annulled', 'cast', 'registered', 'source'))
        for cycle in data['cycles'].values():
            areas = [('Province', 'Santa Fe', cycle['province'])]
            areas.extend(('Department', department_name(key), row) for key, row in cycle['departments'].items())
            for scope, area, row in areas:
                province = scope == 'Province'
                for code, name in cycle['lists'].items():
                    writer.writerow((cycle['date'], scope, area, code, name, row['list_votes'][code],
                                     *[row[k] for k in ('affirmative', 'blank', 'valid_source', 'annulled', 'cast')],
                                     cycle['registered_province'] if province else None,
                                     cycle['definitive_tally'] if province else cycle['source_url']))

    def contest(year, cycle, row, area, province=False):
        lists = cycle['lists']
        leader = max(lists, key=lambda code: row['list_votes'][code])
        registered = cycle['registered_province']
        turnout = f' · {pct(row["cast"], registered)} turnout' if registered else ''
        result = (f'<strong>Elected province-wide: {escape(cycle["elected"])}</strong>'
                  f'{turnout}'
                  if province else f'Leading list in this department: {escape(lists[leader])}')
        rows = ''.join(f'<tr><th scope="row">{escape(lists[code])}</th><td>{row["list_votes"][code]:,}</td>'
                       f'<td>{pct(row["list_votes"][code], row["affirmative"])}</td></tr>'
                       for code in sorted(lists, key=lambda code: -row['list_votes'][code]))
        return (f'<section><h3><time datetime="{cycle["date"]}">{year}</time></h3><p>{result}.</p>'
                f'<p>{row["cast"]:,} ballots cast · {row["affirmative"]:,} affirmative · {row["blank"]:,} blank'
                f' · {row["annulled"]:,} annulled.</p>'
                f'<div class="ct-table-wrap ct-table" role="region" tabindex="0" aria-label="{escape(area)} {year} list results">'
                f'<table><caption>{escape(area)} · List results</caption><thead><tr><th scope="col">List</th>'
                f'<th scope="col">Votes</th><th scope="col">Share of affirmative votes</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div></section>')

    cycles = data['cycles']
    summary = ''.join(contest(year, cycle, cycle['province'], 'Santa Fe province', province=True)
                      for year, cycle in cycles.items())
    registration = escape(cycles['2011']['registration_source'], quote=True)
    department_links = ' · '.join(f'<a href="#{key.lower().replace(" ", "-")}-votes">{escape(department_name(key))}</a>'
                                  for key in cycles['2019']['departments'])
    departments = []
    for key in cycles['2019']['departments']:
        name = escape(department_name(key))
        tables = ''.join(contest(year, cycle, cycle['departments'][key], department_name(key))
                         for year, cycle in cycles.items() if key in cycle['departments'])
        anchor = key.lower().replace(' ', '-')
        departments.append(f'<details class="gov-state" id="{anchor}"><summary><strong>{name}</strong></summary><div id="{anchor}-votes">{tables}</div></details>')
    sources = ' · '.join(f'<a href="{cycle["definitive_tally"]}">{year} definitive tally</a> '
                         + (f'(<a href="{cycle["source_url"]}">department workbook</a>)' if cycle['departments'] and cycle['source_url'] != cycle['definitive_tally'] else '')
                         for year, cycle in cycles.items())
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Argentina · Santa Fe</p>
<h1>Santa Fe governor elections, 2007–2023</h1>
<p class="sub">Province-wide results for five governor elections. The 2015 tally is province-only; 2007, 2011, 2019 and 2023 cover all 19 departments.</p>{nav}
<p><a href="{ROUTE}-2003">2003 archive: the Ley de Lemas election</a></p></header>
<section class="ct-section"><h2>Province-wide results</h2><div class="gov-state">{summary}</div></section>
<section class="ct-section"><h2>Results by department</h2>
<p>2007, 2011, 2019 and 2023. Department results show where lists received votes, not separate governor contests.</p>
<nav aria-label="Jump to a department"><p>{department_links}</p></nav>
<p><a href="{ROUTE}.csv" download>Download CSV</a> · <a href="{ROUTE}.json">Data and sources (JSON)</a></p>
{''.join(departments)}</section>
<section class="ct-section"><h2>Sources and definitions</h2><p>{sources}.</p>
<p>The <a href="{TRIBUNAL}2022/10/gagr2007.ods">2007 elected roster</a> identifies Hermes Binner as governor. The 2007 workbook records 16,436 annulled ballots separately; the <a href="https://www.santafe.gov.ar/archivos/estadisticas/Santa_Fe_en_Cifras.pdf#page=42">provincial statistical summary</a> reports an other-votes total that exceeds the other lists by exactly that count. The archive does not show 2007 turnout without a verified registration denominator.</p>
<p>The 2007 and 2011 workbooks separate the city and surrounding areas of La Capital and Rosario. Atlas combines each pair into its department and preserves original section IDs in JSON. The <a href="{registration}">2011 provincial registration count</a> comes from a separate report for Santa Fe’s Ministry of Justice and Human Rights.</p>
<p>List shares divide by affirmative votes, excluding blanks. The tribunal's valid-vote subtotal includes blanks.
The CSV repeats area totals on each list row; count each area once. Turnout is shown only where provincial registration is verified.
List names are as reported for each election; similar names do not establish a continuous coalition.</p></section></div>'''
    (page / 'santa-fe-governors.html').write_text(shell('Santa Fe governor elections, 2007–2023',
        'Definitive Santa Fe governor totals for 2007, 2011, 2015, 2019 and 2023, with department results for four cycles.',
        ROUTE, body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/governors-v1.css">'),
        encoding='utf-8')
