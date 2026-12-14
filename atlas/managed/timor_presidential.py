"""Court-certified Timor-Leste presidential totals and runoff area results."""
from election_disclosures import STYLESHEET_LINK
import csv
import json
from html import escape
from pathlib import Path

DATA = Path(__file__).with_name('timor') / 'presidential-2022.json'
AREAS = ('Aileu', 'Ainaro', 'Baucau', 'Bobonaro', 'Covalima', 'Dili', 'Ermera', 'Lautém', 'Liquiçá', 'Manatuto', 'Manufahi', 'Oé-cusse Ambeno (RAEOA)', 'Viqueque', 'Australia', 'South Korea', 'Portugal', 'United Kingdom', 'Northern Ireland')


def load_tl_presidential():
    d = json.loads(DATA.read_text(encoding='utf-8'))
    if d['country'] != 'TLS' or tuple(a['name'] for a in d['areas']) != AREAS:
        raise ValueError('Invalid Timor-Leste election scope')
    for key, date, count, valid in [('first', '2022-03-19', 16, 651859), ('runoff', '2022-04-19', 2, 640967)]:
        r = d[key]; candidates = r['candidates']
        counts = [r[k] for k in ('registered', 'voters', 'valid', 'blank', 'invalid', 'rejected', 'abandoned')]
        if (r['date'] != date or r['valid'] != valid or len(candidates) != count or len({c[0] for c in candidates}) != count or
                any(type(n) is not int or n < 0 for n in counts + [c[1] for c in candidates]) or
                sum(c[1] for c in candidates) != valid or sum(counts[2:]) != r['voters'] or r['voters'] > r['registered']):
            raise ValueError('Timor-Leste national totals do not reconcile')
    for i, area in enumerate(d['areas']):
        if area['scope'] != ('domestic' if i < 13 else 'overseas') or len(area['votes']) != 2 or any(type(v) is not int or v < 0 for v in area['votes']) or not sum(area['votes']):
            raise ValueError('Invalid Timor-Leste runoff area')
    if [sum(a['votes'][i] for a in d['areas']) for i in range(2)] != [398028, 242939] or [sum(a['votes'][i] for a in d['areas'][:13]) for i in range(2)] != [397085, 241973]:
        raise ValueError('Timor-Leste area totals do not reconcile')
    return d


def build_tl_presidential(target, shell):
    d = load_tl_presidential(); dest = Path(target) / 'world/tls'; dest.mkdir(parents=True, exist_ok=True)
    (dest / 'presidential.json').write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (dest / 'presidential.csv').open('w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['date', 'round', 'area', 'scope', 'candidate', 'votes', 'valid_candidate_votes', 'source'])
        for stage in ('first', 'runoff'):
            r = d[stage]
            for name, votes in r['candidates']:
                w.writerow([r['date'], stage, 'National including overseas', 'national', name, votes, r['valid'], r['source']])
        for area in d['areas']:
            for (name, _), votes in zip(d['runoff']['candidates'], area['votes'], strict=True):
                w.writerow([d['runoff']['date'], 'runoff', area['name'], area['scope'], name, votes, sum(area['votes']), d['areas_source']])
    def table(candidates, total, caption):
        rows = ''.join(f'<tr><th scope="row">{escape(name)}</th><td>{votes:,}</td><td>{100*votes/total:.2f}%</td></tr>' for name, votes in sorted(candidates, key=lambda c: -c[1]))
        return f'<div class="election-disclosure-year"><table><caption>{escape(caption)}</caption><thead><tr><th scope="col">Candidate</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th></tr></thead><tbody>{rows}</tbody></table></div>'
    rounds = []
    for key, title in [('first', 'First round'), ('runoff', 'Runoff')]:
        r = d[key]
        rounds.append(f'<section class="ct-section"><h2>{title} · {r["date"]}</h2>{table(r["candidates"], r["valid"], title+" national results including overseas")}<p>{r["valid"]:,} valid votes · {r["voters"]:,} voters · {r["registered"]:,} registered electors</p><p><a href="{escape(r["source"], quote=True)}">Court-certified national results</a></p></section>')
    areas = []
    for i, area in enumerate(d['areas'], 1):
        names = [c[0] for c in d['runoff']['candidates']]
        rows = list(zip(names, area['votes'], strict=True))
        areas.append(f'<details class="panel election-disclosure-region" id="area-{i}"><summary>{escape(area["name"])}{" · overseas" if area["scope"] == "overseas" else ""}</summary>{table(rows, sum(area["votes"]), area["name"]+" runoff")}</details>')
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Timor-Leste · Presidential election</p><h1>Presidential election, 2022</h1><p class="sub">Explore both national rounds and runoff results across the 13 domestic election areas and five overseas voting locations.</p><nav aria-label="Timor-Leste results"><a href="/world/tls">Parliamentary results</a> · <a href="/compare-countries?first=TLS">Compare countries</a> · <a href="/coverage">Coverage</a></nav></header>
<section class="ct-section"><p>José Ramos Horta led the first round and won the runoff. Presidential votes are separate from the 2023 parliamentary party-list election. Candidate shares use valid candidate votes, not all voters or registered electors.</p><p><a href="/world/tls/presidential.csv">Download CSV</a> · <a href="/world/tls/presidential.json">Download JSON</a></p></section>{''.join(rounds)}
<section class="ct-section"><h2>Explore runoff areas</h2><p>Open an area to compare the two candidates. Domestic election areas and overseas voting locations are listed separately; these are the 2022 reporting boundaries.</p>{''.join(areas)}</section>
<section class="ct-section"><h2>Sources and accounting</h2><p>National candidate counts come from the Court of Appeal decisions linked above; local runoff counts come from the <a href="{escape(d['areas_source'], quote=True)}">Ministry of State Administration report</a>. Its 13 domestic and five overseas rows sum to the court's national candidate totals. The report does not give area-level turnout in this table.</p><p>The court’s listed valid, blank, invalid and rejected ballots fall 53 short of reported voters in the first round and 17 short in the runoff. The <a href="{escape(d['observation'], quote=True)}">EU election observation report</a> identifies those amounts as abandoned ballots, which are not separately listed in the court tables. The EU report also misprints one first-round candidate's percentage; shares here are calculated from the court's candidate counts.</p><p>First-round local candidate counts are not indexed. National results include overseas voting; area-level results are available only for the runoff.</p></section></div>'''
    html = shell('Timor-Leste presidential results · Election Atlas', 'Timor-Leste 2022 presidential national and runoff area results.', '/world/tls/presidential', body, '<link rel="stylesheet" href="/countries/profile-v2.css">' + STYLESHEET_LINK)
    (dest / 'presidential.html').write_text(html, encoding='utf-8')
