"""Build state-level results for Brazil's 2026 presidential election."""
import csv
from html import escape
import json
from pathlib import Path
import re

from brazil_2026 import DATASET, EXPECTED, ROUTE as NATIONAL, load_data as load_national

ROUTE = NATIONAL + '-states'
DATA = Path(__file__).with_name('presidential') / 'brazil-2026-states.json'
AREAS = dict(zip(
    'ac al ap am ba ce df es go ma mt ms mg pa pb pr pe pi rj rn rs ro rr sc sp se to zz'.split(),
    ('Acre', 'Alagoas', 'Amapá', 'Amazonas', 'Bahia', 'Ceará', 'Federal District',
     'Espírito Santo', 'Goiás', 'Maranhão', 'Mato Grosso', 'Mato Grosso do Sul',
     'Minas Gerais', 'Pará', 'Paraíba', 'Paraná', 'Pernambuco', 'Piauí',
     'Rio de Janeiro', 'Rio Grande do Norte', 'Rio Grande do Sul', 'Rondônia',
     'Roraima', 'Santa Catarina', 'São Paulo', 'Sergipe', 'Tocantins', 'Overseas'),
    strict=True,
))
FIELDS = {'vv': 'valid_votes', 'tv': 'ballots_cast', 'vb': 'blank',
          'tvn': 'null_total', 'vnt': 'technical_null_included'}


def source_url(code, area):
    return f'https://resultados.tse.jus.br/oficial/ele2026/{code}/dados/{area}/{area}-c0001-e{code:06}-u.json'


def load_data(path=DATA):
    rounds = json.loads(path.read_text(encoding='utf-8'))
    published = []
    for item, control, expected in zip(rounds, load_national()['rounds'], EXPECTED, strict=True):
        turn, day, code = expected[:3]
        national = {c['candidate_id']: c for c in control['rows']}
        totals = dict.fromkeys(national, 0)
        areas = item['areas']
        if item['election'] != code or sorted(a['area'] for a in areas) != sorted(AREAS):
            raise ValueError(f'Invalid Brazil area roster, round {turn}')
        published_areas = []
        for area in sorted(areas, key=lambda a: list(AREAS).index(a['area'])):
            key = area['area']
            votes = area['votes']
            counts = {label: area[field] for field, label in FIELDS.items()}
            if (area['source'] != source_url(code, key) or
                    not re.fullmatch(r'[0-9a-f]{64}', area['sha256']) or
                    set(votes) != set(national) or
                    any(type(v) is not int or v < 0 for v in (*counts.values(), *votes.values())) or
                    sum(votes.values()) != counts['valid_votes'] or not counts['valid_votes'] or
                    counts['valid_votes'] + counts['blank'] + counts['null_total'] != counts['ballots_cast'] or
                    counts['technical_null_included'] > counts['null_total']):
                raise ValueError(f'Brazil area totals do not reconcile: {key}, round {turn}')
            for cid, count in votes.items():
                totals[cid] += count
            candidates = [
                dict(candidate_id=cid, candidate=national[cid]['name'], party=national[cid]['party'], votes=count)
                for cid, count in sorted(votes.items(), key=lambda pair: (-pair[1], pair[0]))
            ]
            published_areas.append(dict(area=key.upper(), name=AREAS[key],
                kind={'zz': 'overseas', 'df': 'federal_district'}.get(key, 'state'),
                source=area['source'], source_sha256=area['sha256'], candidates=candidates, **counts))
        if (totals != {cid: row['votes'] for cid, row in national.items()} or
                any(sum(a[field] for a in published_areas) != control[field] for field in FIELDS.values())):
            raise ValueError(f'Brazil area returns do not reconcile to national round {turn}')
        published.append(dict(round=turn, date=day, areas=published_areas))
    return dict(country='BRA', office='president', scope='state_federal_district_overseas', rounds=published)


def build_brazil_2026_states(target, shell, nav, assets):
    data = load_data()
    root = target / ROUTE.lstrip('/')
    root.parent.mkdir(parents=True, exist_ok=True)
    sections, area_sections = [], []
    for item, anchor, label in zip(data['rounds'], ('first-round', 'runoff'), ('First round', 'Runoff'), strict=True):
        summaries, details = [], []
        for a in item['areas']:
            name = escape(a['name'])
            area_id = f'{anchor}-{a["area"].lower()}'
            valid = a['valid_votes']
            leaders = [r for r in a['candidates'] if r['votes'] == a['candidates'][0]['votes']]
            leader_names = ' / '.join(f'{escape(r["candidate"])} ({escape(r["party"])})' for r in leaders)
            summaries.append(f'<tr><th scope="row"><a href="#{area_id}">{name}</a></th>'
                             f'<td>{leader_names}</td><td>{100 * leaders[0]["votes"] / valid:.2f}%</td>'
                             f'<td>{valid:,}</td></tr>')
            rows = ''.join(f'<tr><th scope="row">{escape(r["candidate"])}</th><td>{escape(r["party"])}</td>'
                           f'<td>{r["votes"]:,}</td><td>{100 * r["votes"] / valid:.2f}%</td></tr>'
                           for r in a['candidates'])
            details.append(f'<section id="{area_id}"><h3>{name}</h3>'
                f'<p>{a["ballots_cast"]:,} ballots cast · {valid:,} valid · {a["blank"]:,} blank · {a["null_total"]:,} null</p>'
                f'<div class="ct-table-wrap" tabindex="0" role="region" aria-label="{name} {label} candidate results">'
                f'<table><caption>{name}: {label.lower()} candidate results</caption>'
                '<thead><tr><th scope="col">Candidate</th><th scope="col">Party</th>'
                '<th scope="col">Votes</th><th scope="col">Valid share</th></tr></thead>'
                f'<tbody>{rows}</tbody></table></div><p><a href="{escape(a["source"], quote=True)}">Official TSE file: {name}</a>'
                f' · <a href="#{anchor}">Back to {label.lower()} summary</a></p></section>')
        sections.append(f'<section class="ct-section" id="{anchor}"><h2>{label} · {item["date"]}</h2>'
            f'<div class="ct-table-wrap" tabindex="0" role="region" aria-label="{label} area summary">'
            f'<table><caption>{label} leaders by area</caption><thead><tr><th scope="col">Area</th>'
            '<th scope="col">Local vote leader</th><th scope="col">Leader share</th>'
            f'<th scope="col">Valid votes</th></tr></thead><tbody>{"".join(summaries)}</tbody></table></div>'
            '</section>')
        area_sections.append(f'<section class="ct-section"><h2>{label} · Detailed results</h2>{"".join(details)}</section>')
    body = f"""<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Brazil · Presidential results by area</p>
<h1>2026 presidential results by state</h1>
<p class="sub">Official results for all 26 states and the Federal District, with overseas votes shown separately.</p></header>{nav}
<p><a href="{NATIONAL}">National results</a> · <a href="#first-round">First round</a> · <a href="#runoff">Runoff</a>
 · <a href="{ROUTE}.csv" download>Download CSV</a> · <a href="{ROUTE}.json">Download JSON</a></p>
{''.join(sections)}{''.join(area_sections)}<section class="ct-section"><h2>Sources and scope</h2>
<p>Shares use valid votes. A local vote leader is not a separate election winner. Both rounds reconcile to the national totals.
This is a breakdown of the presidential vote, not governor, legislative or municipal results.
<a href="{DATASET}">TSE’s 2026 results archive</a>.</p></section></div>"""
    css = '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets
    root.with_suffix('.html').write_text(shell('Brazil 2026 presidential results by state · Election Atlas',
        'Official results by state for both rounds of Brazil’s 2026 presidential election.', ROUTE, body, css), encoding='utf-8')
    root.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False) + '\n', encoding='utf-8')
    with root.with_suffix('.csv').open('w', encoding='utf-8', newline='') as f:
        cols = ('round', 'date', 'area', 'name', 'kind', 'candidate_id', 'candidate', 'party', 'votes',
                *FIELDS.values(), 'source', 'source_sha256')
        writer = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore')
        writer.writeheader()
        for r in data['rounds']:
            for a in r['areas']:
                for c in a['candidates']:
                    writer.writerow(dict(a, round=r['round'], date=r['date'], **c))
