"""Certified Peru 2026 first-round national and geographic returns."""
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).with_name('peru-2026-first.json')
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


def build_peru_2026(target, shell, nav, assets):
    d = load_peru_2026()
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
    cards = []
    for i, area in enumerate(d['areas'], 1):
        valid = sum(area['votes'])
        choices = sorted(zip(d['parties'], area['votes'], strict=True), key=lambda pair: -pair[1])
        rows = ''.join(f'<tr><th scope="row">{escape(name)}</th><td>{votes:,}</td><td>{100 * votes / valid:.2f}%</td></tr>'
                       for name, votes in choices if name != d['parties'][-1])
        cards.append(f'<details class="panel chl-first-region"><summary>{escape(area["name"])} · {valid:,} valid votes</summary>'
                     f'<p>{area["blank"]:,} blank · {area["invalid"]:,} invalid · {area["cast"]:,} ballots cast</p>'
                     f'<div class="ct-table-wrap" tabindex="0" role="region" aria-label="{escape(area["name"], quote=True)} organization votes">'
                     f'<table><caption>{escape(area["name"])} · first-round votes</caption><thead><tr><th scope="col">Organization</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th></tr></thead><tbody>{rows}</tbody></table></div></details>')
    first_source = escape(d['source'], quote=True)
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Peru · Presidential election</p><h1>2026 first round by area</h1>
<p class="sub">Explore the electoral tribunal’s first-round votes in 25 domestic areas and five overseas continents.</p>{nav}</header>
<section class="ct-section"><h2>National result · 12 April</h2><p>Fuerza Popular received 2,877,678 votes and Juntos por el Perú received 2,015,114. Neither won an outright majority, so a runoff followed. The national total includes votes abroad.</p>
<p>16,738,039 valid · 2,372,895 blank · 1,056,811 invalid · 20,167,745 ballots cast</p><p><a href="/countries/per/presidential-2026.csv">Download area CSV</a> · <a href="/countries/per/presidential-2026.json">Download JSON</a> · <a href="/compare-countries?first=PER">Compare Peru</a></p></section>
<section class="ct-section"><h2>Domestic areas</h2><p>Open an area to see its organization totals. Callao is a constitutional province; Lima is the tribunal’s department-level grouping.</p>{''.join(cards[:25])}</section>
<section class="ct-section"><h2>Votes abroad</h2><p>Overseas votes are shown separately by continent, following the tribunal’s reporting.</p>{''.join(cards[25:])}</section>
<section class="ct-section"><h2>Sources and limitations</h2><p>The <a href="{first_source}">signed JNE first-round proclamation</a> reports the organization totals and geographic groupings. Each area and organization reconciles to the national total. Shares are of valid votes, excluding blank and invalid ballots.</p>
<p>The tribunal assigned the votes for the excluded PTE-Perú ticket to invalid ballots; the proclamation lists that organization with zero valid votes. The area tables omit that zero row, while the downloads preserve it. Candidate names are not assigned to the first-round organization totals in this view.</p>
<p>The <a href="{RUNOFF_SOURCE}">certified 7 June runoff</a> elected Keiko Fujimori; its national results appear in the <a href="/compare/per">Peru comparison</a>. Runoff geography and first-round provinces and districts are not indexed here.</p></section></div>'''
    page = shell('Peru 2026 first round by area · Election Atlas', 'Official Peru 2026 presidential first-round votes by domestic area and overseas continent.', '/countries/per/presidential-2026', body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/chile-first-rounds-v1.css">')
    (dest / 'presidential-2026.html').write_text(page, encoding='utf-8')
