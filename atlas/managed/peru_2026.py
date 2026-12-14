"""Certified Peru 2026 presidential national and geographic returns."""
from election_disclosures import STYLESHEET_LINK
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).with_name('peru-2026-first.json')
RUNOFF_DATA = Path(__file__).with_name('peru-2026-runoff.json')
NAMES = ('Amazonas', 'Áncash', 'Apurímac', 'Arequipa', 'Ayacucho', 'Cajamarca', 'Callao', 'Cusco', 'Huancavelica', 'Huánuco', 'Ica', 'Junín', 'La Libertad', 'Lambayeque', 'Lima', 'Loreto', 'Madre de Dios', 'Moquegua', 'Pasco', 'Piura', 'Puno', 'San Martín', 'Tacna', 'Tumbes', 'Ucayali', 'África', 'América', 'Asia', 'Europa', 'Oceanía')
RUNOFF_SOURCE = 'https://busquedas.elperuano.pe/dispositivo/NL/2531916-1'


def load_peru_2026():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    parties, national, areas = d['parties'], d['national'], d['areas']
    if (d['country'] != 'PER' or d['date'] != '2026-04-12' or len(parties) != 36
            or len(set(parties)) != 36 or len(national) != 36 or tuple(a['name'] for a in areas) != NAMES
            or parties[:2] != ['FUERZA POPULAR', 'JUNTOS POR EL PERÚ']
            or national[:2] != [2877678, 2015114] or national[-1] != 0
            or sum(national) != 16738039):
        raise ValueError('Invalid Peru 2026 national return')
    for area in areas:
        votes = area['votes']
        figures = votes + [area['blank'], area['invalid'], area['cast']]
        if (len(votes) != len(parties) or votes[-1] != 0 or any(type(v) is not int or v < 0 for v in figures)
                or sum(votes) == 0
                or sum(votes) + area['blank'] + area['invalid'] != area['cast']):
            raise ValueError('Invalid Peru 2026 geographic return')
    if ([sum(a['votes'][i] for a in areas) for i in range(36)] != national
            or sum(a['blank'] for a in areas) != 2372895
            or sum(a['invalid'] for a in areas) != 1056811
            or sum(a['cast'] for a in areas) != 20167745):
        raise ValueError('Peru geographic returns do not reconcile to national totals')
    return d


def load_peru_2026_runoff():
    d = json.loads(RUNOFF_DATA.read_text(encoding='utf-8'))
    areas = d['areas']
    if (d['country'] != 'PER' or d['date'] != '2026-06-07'
            or d['parties'] != ['FUERZA POPULAR', 'JUNTOS POR EL PERÚ']
            or d['national'] != [9223396, 9173755]
            or tuple(a['name'] for a in areas) != NAMES):
        raise ValueError('Invalid Peru 2026 runoff return')
    for area in areas:
        votes = area['votes']
        figures = votes + [area['blank'], area['invalid'], area['cast']]
        if (len(votes) != 2 or any(type(v) is not int or v < 0 for v in figures)
                or not sum(votes) or sum(figures[:4]) != area['cast']):
            raise ValueError('Invalid Peru 2026 runoff area')
    if ([sum(a['votes'][i] for a in areas) for i in range(2)] != d['national']
            or sum(a['blank'] for a in areas) != 118396
            or sum(a['invalid'] for a in areas) != 1167836
            or sum(a['cast'] for a in areas) != 19683383):
        raise ValueError('Peru runoff areas do not reconcile to national totals')
    return d


def build_peru_2026(target, shell, nav, assets):
    d = load_peru_2026()
    runoff = load_peru_2026_runoff()
    dest = Path(target) / 'countries/per'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'presidential-2026.json').write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (dest / 'presidential-2026.csv').open('w', encoding='utf-8', newline='') as file:
        w = csv.writer(file)
        w.writerow(['date', 'scope', 'area', 'organization', 'votes', 'valid_votes', 'blank', 'invalid', 'ballots_cast', 'source'])
        for i, area in enumerate(d['areas']):
            for name, votes in zip(d['parties'], area['votes'], strict=True):
                w.writerow([d['date'], 'domestic' if i < 25 else 'overseas_continent', area['name'], name, votes,
                            sum(area['votes']), area['blank'], area['invalid'], area['cast'], d['source']])
    (dest / 'presidential-2026-runoff.json').write_text(json.dumps(runoff, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (dest / 'presidential-2026-runoff.csv').open('w', encoding='utf-8', newline='') as file:
        w = csv.writer(file)
        w.writerow(['date', 'scope', 'area', 'organization', 'votes', 'valid_votes', 'blank', 'invalid', 'ballots_cast', 'source'])
        for i, area in enumerate(runoff['areas']):
            for name, votes in zip(runoff['parties'], area['votes'], strict=True):
                w.writerow([runoff['date'], 'domestic' if i < 25 else 'overseas_continent', area['name'], name, votes,
                            sum(area['votes']), area['blank'], area['invalid'], area['cast'], runoff['source']])
    runoff_cards = []
    for area in runoff['areas']:
        valid = sum(area['votes'])
        choices = sorted(zip(runoff['parties'], area['votes'], strict=True), key=lambda pair: -pair[1])
        rows = ''.join(f'<tr><th scope="row">{escape(name)}</th><td>{votes:,}</td><td>{100 * votes / valid:.2f}%</td></tr>' for name, votes in choices)
        runoff_cards.append(f'<details class="panel election-disclosure-region"><summary>{escape(area["name"])} · {valid:,} valid votes</summary>'
                            f'<p>{area["blank"]:,} blank · {area["invalid"]:,} invalid · {area["cast"]:,} ballots cast</p>'
                            f'<div class="ct-table-wrap" tabindex="0" role="region" aria-label="{escape(area["name"], quote=True)} runoff organization votes">'
                            f'<table><caption>{escape(area["name"])} · runoff votes</caption><thead><tr><th scope="col">Organization</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th></tr></thead><tbody>{rows}</tbody></table></div></details>')
    cards = []
    for i, area in enumerate(d['areas'], 1):
        valid = sum(area['votes'])
        choices = sorted(zip(d['parties'], area['votes'], strict=True), key=lambda pair: -pair[1])
        rows = ''.join(f'<tr><th scope="row">{escape(name)}</th><td>{votes:,}</td><td>{100 * votes / valid:.2f}%</td></tr>'
                       for name, votes in choices if name != d['parties'][-1])
        cards.append(f'<details class="panel election-disclosure-region"><summary>{escape(area["name"])} · {valid:,} valid votes</summary>'
                     f'<p>{area["blank"]:,} blank · {area["invalid"]:,} invalid · {area["cast"]:,} ballots cast</p>'
                     f'<div class="ct-table-wrap" tabindex="0" role="region" aria-label="{escape(area["name"], quote=True)} organization votes">'
                     f'<table><caption>{escape(area["name"])} · first-round votes</caption><thead><tr><th scope="col">Organization</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th></tr></thead><tbody>{rows}</tbody></table></div></details>')
    first_source = escape(d['source'], quote=True)
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Peru · Presidential election</p><h1>2026 presidential votes by area</h1>
<p class="sub">Explore both rounds in 25 domestic areas and five overseas continents, as reported by the electoral tribunal.</p>{nav}</header>
<p><a href="#first-round">First round</a> · <a href="#runoff">Runoff</a></p>
<section class="ct-section" id="first-round"><h2>First round · 12 April</h2><p>Fuerza Popular received 2,877,678 votes and Juntos por el Perú received 2,015,114. Neither won an outright majority, so a runoff followed. The national total includes votes abroad.</p>
<p>16,738,039 valid · 2,372,895 blank · 1,056,811 invalid · 20,167,745 ballots cast</p><p><a href="/countries/per/presidential-2026.csv">Download first-round area CSV</a> · <a href="/countries/per/presidential-2026.json">Download first-round JSON</a> · <a href="/compare-countries?first=PER">Compare Peru</a></p>
<h3>First-round domestic areas</h3><p>Open an area to see its organization totals. Callao is a constitutional province; Lima is the tribunal’s department-level grouping.</p>{''.join(cards[:25])}
<h3>First-round votes abroad</h3><p>Overseas votes are shown separately by continent, following the tribunal’s reporting.</p>{''.join(cards[25:])}</section>
<section class="ct-section" id="runoff"><h2>Runoff · 7 June</h2><p>Keiko Fujimori (Fuerza Popular) received 9,223,396 votes; Roberto Sánchez (Juntos por el Perú) received 9,173,755. The certified count includes votes abroad.</p>
<p>18,397,151 valid · 118,396 blank · 1,167,836 invalid · 19,683,383 ballots cast</p><p><a href="/countries/per/presidential-2026-runoff.csv">Download runoff area CSV</a> · <a href="/countries/per/presidential-2026-runoff.json">Download runoff JSON</a></p>
<h3>Runoff domestic areas</h3><p>Open an area to see its runoff organization totals. Callao is a constitutional province; Lima is the tribunal’s department-level grouping.</p>{''.join(runoff_cards[:25])}<h3>Runoff votes abroad</h3><p>Overseas votes are shown separately by continent.</p>{''.join(runoff_cards[25:])}</section>
<section class="ct-section"><h2>Sources and limitations</h2><p>The <a href="{first_source}">signed JNE first-round proclamation</a> reports the organization totals and geographic groupings. Each area and organization reconciles to the national total. Shares are of valid votes, excluding blank and invalid ballots.</p>
<p>The tribunal assigned the votes for the excluded PTE-Perú ticket to invalid ballots; the proclamation lists that organization with zero valid votes. The area tables omit that zero row, while the downloads preserve it. Candidate names are not assigned to the first-round organization totals in this view.</p>
<p>The <a href="{escape(runoff["source"], quote=True)}">signed JNE runoff proclamation</a> reports the 30 geographic groupings. Both organizations and ballot categories reconcile to the national result. Provinces and districts are not indexed here. See the <a href="/compare/per">Peru comparison</a> for the national series.</p></section></div>'''
    page = shell('Peru 2026 presidential votes by area · Election Atlas', 'Official Peru 2026 presidential votes in both rounds by domestic area and overseas continent.', '/countries/per/presidential-2026', body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css">' + STYLESHEET_LINK)
    (dest / 'presidential-2026.html').write_text(page, encoding='utf-8')
