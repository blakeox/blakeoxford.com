"""Certified 2026 presidential votes for Cabo Verde and Portugal."""
from election_disclosures import STYLESHEET_LINK
import csv
import json
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).parent / 'presidential'
CPV_NAMES = ('Santo Antão', 'São Vicente', 'São Nicolau', 'Sal', 'Boa Vista', 'Maio', 'Santiago Sul', 'Santiago Norte', 'Fogo', 'Brava', 'África', 'Américas', 'Europa e resto do mundo')


def load_results():
    cv = json.loads((HERE / 'cabo-verde-2026.json').read_text())
    pt = json.loads((HERE / 'portugal-2026.json').read_text())
    if cv['country'] != 'CPV' or cv['date'] != '2026-11-15' or tuple(a['name'] for a in cv['areas']) != CPV_NAMES or len(set(cv['candidates'])) != 6:
        raise ValueError('Invalid Cabo Verde presidential scope')
    for i, area in enumerate(cv['areas']):
        if area['overseas'] != (i >= 10):
            raise ValueError('Incorrect constituency scope')
        validate_area(area, len(cv['candidates']), 1 if area['name'] == 'Santiago Sul' else 0)
    validate_area(cv['national'], 6, 1)
    if cv['national']['valid'] != 129181 or any(sum(a[k] for a in cv['areas']) != cv['national'][k] for k in ('registered', 'cast', 'blank', 'invalid', 'valid')) or [sum(a['votes'][i] for a in cv['areas']) for i in range(6)] != cv['national']['votes']:
        raise ValueError('Cabo Verde constituency totals do not reconcile')
    if pt['country'] != 'PRT' or [(r['date'], r['stage']) for r in pt['rounds']] != [('2026-01-18', 'first'), ('2026-02-08', 'runoff')]:
        raise ValueError('Invalid Portugal presidential scope')
    for r, count in zip(pt['rounds'], (11, 2), strict=True):
        if len(r['candidates']) != count or len({c[0] for c in r['candidates']}) != count:
            raise ValueError('Invalid Portugal candidate list')
        validate_area({**r, 'votes': [c[1] for c in r['candidates']]}, count, 0)
    if [r['valid'] for r in pt['rounds']] != [5642696, 5240563]:
        raise ValueError('Incorrect Portugal national totals')
    for url in [cv['source'], *(r['source'] for r in pt['rounds'])]:
        if urlsplit(url).scheme != 'https' or not urlsplit(url).netloc:
            raise ValueError('Invalid presidential source URL')
    return cv, pt


def validate_area(row, count, difference):
    values = [row[k] for k in ('registered', 'cast', 'blank', 'invalid', 'valid')] + row['votes']
    if (len(row['votes']) != count or any(type(v) is not int or v < 0 for v in values) or
            not row['valid'] or sum(row['votes']) != row['valid'] or row['valid'] + row['blank'] + row['invalid'] - row['cast'] != difference or row['cast'] > row['registered']):
        raise ValueError('Presidential votes do not reconcile')


def candidate_table(names, row, caption):
    pairs = sorted(zip(names, row['votes'], strict=True), key=lambda p: -p[1])
    body = ''.join(f'<tr><th scope="row">{escape(name)}</th><td>{votes:,}</td><td>{100 * votes / row["valid"]:.2f}%</td></tr>' for name, votes in pairs)
    return f'<table><caption>{escape(caption)}</caption><thead><tr><th scope="col">Candidate</th><th scope="col">Votes</th><th scope="col">Valid share</th></tr></thead><tbody>{body}</tbody></table><p>{row["registered"]:,} registered · {row["cast"]:,} voters · {row["blank"]:,} blank · {row["invalid"]:,} invalid</p>'


def build_presidential(target, shell):
    cv, pt = load_results()
    target = Path(target)
    css = '<link rel="stylesheet" href="/countries/profile-v2.css">' + STYLESHEET_LINK
    regions = ''.join(f'<details class="panel election-disclosure-region" id="constituency-{i}"><summary>{escape(area["name"])}{" · overseas" if area["overseas"] else ""}</summary><div class="election-disclosure-year">{candidate_table(cv["candidates"], area, area["name"])}</div></details>' for i, area in enumerate(cv['areas'], 1))
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Cabo Verde · Presidential election</p><h1>Presidential results by constituency</h1><p class="sub">Official results for 15 November 2026, including all ten domestic and three overseas constituencies.</p><nav aria-label="Cabo Verde results"><a href="/world/cpv">Legislative results</a> · <a href="/compare-countries">Compare countries</a> · <a href="/coverage">Coverage</a></nav></header>
<section class="ct-section"><h2>National result</h2><p>José Maria Pereira Neves won in the first round. Candidate shares use valid votes; blank and invalid ballots are excluded.</p><div class="election-disclosure-year">{candidate_table(cv['candidates'], cv['national'], 'National result including overseas')}</div><p><a href="/world/cpv/presidential.csv">Download CSV</a> · <a href="/world/cpv/presidential.json">Download data JSON</a></p></section>
<section class="ct-section"><h2>Explore constituencies</h2><p>Open a constituency to see all candidates. Overseas constituencies are separate from domestic results.</p>{regions}</section>
<section class="ct-section"><h2>Source and accounting</h2><p><a href="{escape(cv['source'], quote=True)}">Official CNE gazette, Edital 02/EleiçãoPresidencial/2026</a>. The gazette reports 34,483 voters in Santiago Sul, while its 33,872 valid, 452 blank and 160 invalid ballots total 34,484. The same one-ballot difference appears nationally. We preserve the published values; candidate totals reconcile to valid votes.</p><p>Candidate Gilson Alves challenged the result; the Constitutional Court rejected the application as premature, without deciding its merits. The CNE subsequently proclaimed the result. <a href="https://cne.cv/sala_de_imprensa_/presidenciais-2026-tribunal-constitucional-rejeita-contestacao-dos-resultados-eleitorais-apresentada-por-gilson-alves/">CNE account of the court decision</a> · <a href="https://cne.cv/sala_de_imprensa_/cne-proclama-jose-maria-neves-presidente-da-republica-eleito-com-6396-dos-votos/">CNE proclamation</a>.</p></section></div>'''
    write(target, 'world/cpv/presidential', shell('Cabo Verde presidential results · Election Atlas', 'Official 2026 presidential results by constituency.', '/world/cpv/presidential', body, css), cv)
    with (target / 'world/cpv/presidential.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['date', 'area', 'scope', 'candidate', 'votes', 'valid', 'blank', 'invalid', 'cast', 'registered'])
        for area in [{'name': 'National including overseas', 'overseas': False, **cv['national']}, *cv['areas']]:
            for name, votes in zip(cv['candidates'], area['votes'], strict=True):
                w.writerow([cv['date'], area['name'], 'overseas' if area['overseas'] else 'national' if area['name'].startswith('National') else 'domestic', name, votes, area['valid'], area['blank'], area['invalid'], area['cast'], area['registered']])
    sections = []
    for r in pt['rounds']:
        row = {**r, 'votes': [c[1] for c in r['candidates']]}
        sections.append(f'<section class="ct-section"><h2>{"First round" if r["stage"] == "first" else "Runoff"} · {r["date"]}</h2><div class="election-disclosure-year">{candidate_table([c[0] for c in r["candidates"]], row, r["date"])}</div><p><a href="{escape(r["source"], quote=True)}">Official CNE result</a></p></section>')
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Portugal · Presidential election</p><h1>Presidential election, 2026</h1><p class="sub">Compare the official national first-round and runoff counts, including overseas voters.</p><nav aria-label="Portugal results"><a href="/iberia/prt">Portugal profile</a> · <a href="/iberia/prt/constituencies">Parliamentary constituencies</a> · <a href="/compare-countries">Compare countries</a></nav></header><p>António José Martins Seguro led the first round and was elected in the runoff. Presidential votes are separate from parliamentary seat allocations.</p>{''.join(sections)}<section class="ct-section"><h2>Sources and limits</h2><p>The CNE notes the runoff's published register omits 13,849 net registered voters and that 5,347 valid votes, 25 blank and 43 invalid votes were omitted from the tabulation. Counts shown are the published official totals, not adjusted figures; consult the source for details. First-round shares and runoff shares use valid votes, excluding blank and invalid ballots. Local presidential returns are not indexed here.</p><p><a href="/iberia/prt/presidential.json">Download data JSON</a></p></section></div>'''
    write(target, 'iberia/prt/presidential', shell('Portugal presidential results · Election Atlas', 'Official 2026 presidential first-round and runoff totals.', '/iberia/prt/presidential', body, css), pt)


def write(target, route, html, data):
    path = target / route
    path.parent.mkdir(parents=True, exist_ok=True)
    path.with_suffix('.html').write_text(html, encoding='utf-8')
    path.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
