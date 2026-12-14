"""Official Panama 2024 presidential votes by tribunal grouping and circuit."""
from election_disclosures import STYLESHEET_LINK
import csv
import json
from html import escape
from pathlib import Path

from panama.extract import DIGEST, NAMES, PDF, SOURCE

DATA = Path(__file__).parent / 'panama/presidential-2024.json'
GROUPS = ('Bocas del Toro', 'Coclé', 'Colón', 'Chiriquí', 'Darién', 'Herrera', 'Los Santos', 'Panamá', 'Veraguas', 'Comarca Kuna Yala', 'Comarca Ngäbe Buglé', 'Panamá Oeste', 'Voto Adelantado')
CIRCUITS = (1, 4, 2, 6, 2, 3, 2, 6, 4, 2, 3, 4, 0)
NATIONAL = [133800, 778763, 259030, 559568, 364536, 4594, 150325, 24563]


def load_data():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    if (data['country'] != 'PAN' or data['date'] != '2024-05-05' or data['sha256'] != DIGEST or
            data['source'] != SOURCE or data['pdf'] != PDF or data['candidates'] != NAMES or
            tuple(g['name'] for g in data['groups']) != GROUPS or
            tuple(len(g['circuits']) for g in data['groups']) != CIRCUITS):
        raise ValueError('Invalid Panama result scope')
    names = []
    for group in data['groups']:
        validate_row(group)
        for circuit in group['circuits']:
            validate_row(circuit); names.append(circuit['name'])
        if group['circuits'] and [sum(c['votes'][i] for c in group['circuits']) for i in range(8)] != group['votes']:
            raise ValueError('Panama circuit totals do not reconcile')
    if len(set(names)) != 39 or any(not n.startswith('Circuito ') for n in names):
        raise ValueError('Invalid Panama circuit labels')
    national = data['national']; validate_row(national)
    if national['valid'] != 2275179 or national['votes'] != NATIONAL or [sum(g['votes'][i] for g in data['groups']) for i in range(8)] != NATIONAL:
        raise ValueError('Panama national totals do not reconcile')
    return data


def validate_row(row):
    if (len(row['votes']) != 8 or any(type(v) is not int or v < 0 for v in row['votes']) or
            type(row['valid']) is not int or row['valid'] <= 0 or sum(row['votes']) != row['valid']):
        raise ValueError('Invalid Panama candidate return')


def table(row, candidates):
    pairs = sorted(zip(candidates, row['votes'], strict=True), key=lambda x: -x[1])
    result = ''.join(f'<tr><th scope="row">{escape(n)}</th><td>{v:,}</td><td>{100*v/row["valid"]:.2f}%</td></tr>' for n, v in pairs)
    return f'<div class="election-disclosure-year"><table><caption>{escape(row["name"])} · 2024 presidential votes</caption><thead><tr><th scope="col">Candidate</th><th scope="col">Votes</th><th scope="col">Valid share</th></tr></thead><tbody>{result}</tbody></table></div>'


def build_panama(target, shell, nav, assets):
    data = load_data(); target = Path(target); folder = target / 'countries/pan'; folder.mkdir(parents=True, exist_ok=True)
    (folder / 'presidential-2024.json').write_bytes(DATA.read_bytes())
    with (folder / 'presidential-2024.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f); w.writerow(['date', 'scope', 'group', 'area', 'candidate', 'votes', 'valid_votes'])
        for name, votes in zip(data['candidates'], data['national']['votes'], strict=True):
            w.writerow([data['date'], 'national', '', 'National including advance', name, votes, data['national']['valid']])
        for group in data['groups']:
            for scope, row in [('advance' if group['name'] == 'Voto Adelantado' else 'group', group), *(('circuit', c) for c in group['circuits'])]:
                for name, votes in zip(data['candidates'], row['votes'], strict=True):
                    w.writerow([data['date'], scope, group['name'], row['name'], name, votes, row['valid']])
    sections = []
    for i, group in enumerate(data['groups'], 1):
        circuits = ''.join(f'<details class="election-disclosure-region"><summary>{escape(c["name"])} · {c["valid"]:,} valid votes</summary>{table(c, data["candidates"])}</details>' for c in group['circuits'])
        label = 'Advance vote · abroad and eligible domestic voters' if group['name'] == 'Voto Adelantado' else group['name']
        sections.append(f'<details class="panel election-disclosure-region" id="area-{i}"><summary>{escape(label)} · {group["valid"]:,} valid votes</summary>{table(group, data["candidates"])}{circuits}</details>')
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Panama · Presidential election</p><h1>2024 presidential votes by area</h1><p class="sub">Explore the electoral tribunal’s official returns in its 12 geographic groupings and 39 circuits, plus the separate advance vote.</p>{nav}</header>
<section class="ct-section"><h2>National result</h2><p>José Raúl Mulino won the single-round presidential election. Shares use valid votes and exclude blank and invalid ballots. The tribunal groups votes cast for the same candidate across their nominating parties.</p>{table({**data['national'], 'name': 'National including advance vote'}, data['candidates'])}<p><a href="/countries/pan/presidential-2024.csv">Download CSV</a> · <a href="/countries/pan/presidential-2024.json">Download data JSON</a> · <a href="/compare-countries?first=PAN">Compare Panama</a></p></section>
<section class="ct-section"><h2>Explore areas and circuits</h2><p>Open an area for its candidate totals, then open a circuit for the local breakdown. Advance voting is separate and includes registered overseas voters and eligible domestic advance voters.</p>{''.join(sections)}</section>
<section class="ct-section"><h2>Boundaries and sources</h2><p>The tribunal groups Naso Tjër Di with Bocas del Toro and Emberá Wounaan with Darién; Kuna Yala and Ngäbe Buglé appear as separate groupings. The table does not provide separate returns for every comarca. These are 2024 electoral groupings, not necessarily later administrative or electoral boundaries. Do not add circuit figures to their parent totals.</p><p><a href="{PDF}">Tribunal’s published table (PDF)</a> · <a href="{SOURCE}">Source CSV</a> · <a href="https://jnepanama.com/wp-content/uploads/2024/05/Acta-de-Proclamacion-del-Presidente.pdf">National proclamation</a> · <a href="https://sineisen.tribunal-electoral.gob.pa/portal/article?articleId=76573">Advance-vote registers</a> · <a href="https://www.gacetaoficial.gob.pa/storage/gacetas/2022/05/29530_B/GacetaNo_29530b_20220505.pdf">2022 circuit law</a>.</p><p>Shares are recalculated from vote counts: for example, the source prints 50.7% for Arrocha in circuit 12.2, while 150 of 39,284 valid votes is 0.38%. The tribunal’s source reports valid votes; this page does not infer turnout or registered voters. The archived map on the country profile is a separate dataset.</p></section></div>'''
    page = shell('Panama 2024 presidential votes by area', 'Official Panama presidential candidate votes by electoral grouping and circuit in 2024.', '/countries/pan/presidential-2024', body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css">' + STYLESHEET_LINK)
    (folder / 'presidential-2024.html').write_text(page, encoding='utf-8')
