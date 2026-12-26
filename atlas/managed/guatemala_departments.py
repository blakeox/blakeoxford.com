"""FOCO's tabulation of Guatemala's 2023 preliminary presidential results."""
from election_disclosures import STYLESHEET_LINK
import csv
import json
from html import escape
from pathlib import Path
from urllib.parse import urlparse

DATA = Path(__file__).with_name('guatemala-2023-trep.json')
FOCO = 'https://focoguatemala.org/2023/10/04/resultados-a-nivel-nacional-elecciones-2023/'
FINAL = 'https://tse.org.gt/images/memoriaselec/me/2023_Memoria_Elecciones.pdf#page=333'
FIRST = {'AZUL', 'BIEN', 'CABAL', 'CAMBIO', 'CREO', 'ELEFANTE', 'FCN-NACION', 'MI FAMILIA', 'NULOS O BLANCO', 'PHG', 'PIN', 'PPN', 'PR', 'SEMILLA', 'TODOS', 'UNE', 'UR', 'URNG-MAIZ WINAQ', 'VALOR UNIONISTA', 'VAMOS', 'VICTORIA', 'VIVA', 'VOS'}
RUNOFF = {'SEMILLA', 'UNE', 'NULOS O BLANCO'}
AREAS = {'Alta Verapaz', 'Baja Verapaz', 'Central District', 'Chimaltenango', 'Chiquimula', 'El Progreso', 'Escuintla', 'Guatemala (excluding Central District)', 'Huehuetenango', 'Izabal', 'Jalapa', 'Jutiapa', 'Petén', 'Quetzaltenango', 'Quiché', 'Retalhuleu', 'Sacatepéquez', 'San Marcos', 'Santa Rosa', 'Sololá', 'Suchitepéquez', 'Totonicapán', 'Zacapa'}


def load_data():
    groups = json.loads(DATA.read_text(encoding='utf-8'))
    names = [g['name'] for g in groups]
    if len(groups) != 23 or set(names) != AREAS:
        raise ValueError('Invalid Guatemala geographic scope')
    for group in groups:
        if urlparse(group['source']).hostname != 'focoguatemala.org':
            raise ValueError('Invalid source')
        for stage, expected in [('first', FIRST), ('runoff', RUNOFF)]:
            votes = group[stage]
            if set(votes) != expected or any(type(v) is not int or v < 0 for v in votes.values()) or sum(votes.values()) == 0:
                raise ValueError('Invalid Guatemala return')
    # Published domestic components only; US overseas ballots are not in this table.
    for stage, party, expected in [('first', 'UNE', 881535), ('first', 'SEMILLA', 654370), ('runoff', 'UNE', 1567311), ('runoff', 'SEMILLA', 2440460)]:
        if sum(g[stage][party] for g in groups) != expected:
            raise ValueError('Guatemala source totals changed')
    return groups


def build_guatemala_departments(target, shell, nav, assets):
    groups = load_data()
    dest = Path(target) / 'countries/gtm'; dest.mkdir(parents=True, exist_ok=True)
    (dest / 'departments.json').write_text(json.dumps({'status': 'preliminary tabulation, not certified', 'scope': '22 departments, with Central District separate; overseas excluded', 'source': FOCO, 'groups': groups}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (dest / 'departments.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['date', 'status', 'area', 'choice', 'votes', 'area_ballots', 'source'])
        for g in groups:
            for stage, date in [('first', '2023-06-25'), ('runoff', '2023-08-20')]:
                for choice, votes in g[stage].items():
                    w.writerow([date, 'preliminary tabulation, not certified', g['name'], choice, votes, sum(g[stage].values()), g['source']])
    sections = []
    for i, g in enumerate(groups):
        rounds = []
        for stage, label in [('first', 'First round · 25 June'), ('runoff', 'Runoff · 20 August')]:
            votes = g[stage]; total = sum(votes.values())
            rows = ''.join(f'<tr><th scope="row">{escape(name)}</th><td>{count:,}</td><td>{100*count/total:.2f}%</td></tr>' for name, count in sorted(votes.items(), key=lambda item: -item[1]))
            rounds.append(f'<div class="election-disclosure-year"><h3>{label}</h3><table><caption>{escape(g["name"])} · {total:,} preliminary ballots</caption><thead><tr><th scope="col">Party or blank / invalid</th><th scope="col">Votes</th><th scope="col">Share of ballots</th></tr></thead><tbody>{rows}</tbody></table></div>')
        sections.append(f'<details class="panel election-disclosure-region" id="area-{i+1}"><summary>{escape(g["name"])}</summary>{"".join(rounds)}<p><a href="{escape(g["source"], quote=True)}">FOCO area tables</a></p></details>')
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Guatemala · Presidential election</p><h1>2023 preliminary votes by area</h1><p class="sub">Explore both rounds in all 22 departments, with the Central District shown separately.</p>{nav}</header>
<section class="ct-section"><h2>Read these results carefully</h2><p><strong>Preliminary tabulation, not certified:</strong> FOCO compiled these results from the election tribunal’s preliminary reporting system. Its national totals differ from the tribunal’s final certified counts. For example, FOCO reports 881,592 UNE and 654,534 SEMILLA first-round votes nationwide; the final counts are 888,924 and 653,486. Do not sum these local figures into the certified national result.</p><p>Guatemala department excludes the Central District, which is listed separately. Overseas votes in the United States are not included in these local tables. Blank and invalid ballots are combined in the source. Shares below use all reported ballots in each area, including blank and invalid ballots; they are not turnout or shares of registered voters.</p><p><a href="/countries/gtm/departments.csv">Download preliminary CSV</a> · <a href="/countries/gtm/departments.json">Download preliminary JSON</a> · <a href="/compare-countries?first=GTM">Compare Guatemala’s certified national result</a></p></section>
<section class="ct-section"><h2>Explore areas</h2><p>Open an area for both rounds and all reported choices.</p>{''.join(sections)}</section>
<section class="ct-section"><h2>Sources and limitations</h2><p><a href="{FOCO}">FOCO national tables and methodology</a> · <a href="{FINAL}">Tribunal certified national results</a>.</p><p>Each area links to its own FOCO tables. The local figures are a secondary compilation of preliminary reporting; final certified local returns are not indexed here. The source combines blank and invalid ballots, and does not establish turnout in these tables.</p></section></div>'''
    html = shell('Guatemala preliminary presidential votes by area', 'Explore preliminary 2023 presidential votes in Guatemala by area.', '/countries/gtm/departments', body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css">' + STYLESHEET_LINK)
    (dest / 'departments.html').write_text(html, encoding='utf-8')
