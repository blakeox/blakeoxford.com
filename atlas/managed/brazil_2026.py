"""Brazil's 2026 final national presidential returns from TSE."""
import csv
from html import escape
import json
from pathlib import Path

ROUTE = '/countries/bra/presidential-2026'
DATA = Path(__file__).with_name('presidential') / 'brazil-2026.json'
DATASET = 'https://dadosabertos.tse.jus.br/dataset/resultados-2026'
EXPECTED = (
    (1, '2026-10-04', 6257, 12, 119300788, 125275835, 2300798, 3674249, 5246),
    (2, '2026-10-25', 6258, 2, 124082273, 128236074, 1430496, 2723305, 0),
)


def load_data():
    data = json.loads(DATA.read_text(encoding='utf-8'))
    if (data['country'], data['office'], data['scope']) != ('BRA', 'president', 'national'):
        raise ValueError('Invalid Brazil presidential scope')
    for item, expected in zip(data['rounds'], EXPECTED, strict=True):
        turn, day, code, count, valid, cast, blank, null, technical = expected
        rows = item['rows']
        figures = [item[k] for k in ('valid_votes', 'ballots_cast', 'blank', 'null_total', 'technical_null_included')]
        if ((item['round'], item['date']) != (turn, day) or
                item['source'] != f'https://resultados.tse.jus.br/oficial/ele2026/{code}/dados/br/br-c0001-e{code:06}-u.json' or
                len(rows) != count or len({r['candidate_id'] for r in rows}) != count or
                [r['rank'] for r in rows] != list(range(1, count + 1)) or
                tuple(figures) != (valid, cast, blank, null, technical) or
                any(type(r['votes']) is not int or r['votes'] < 1 or r['vote_type'] != 'Válido' for r in rows) or
                sum(r['votes'] for r in rows) != valid or valid + blank + null != cast):
            raise ValueError(f'Brazil 2026 round {turn} does not reconcile')
    first, runoff = data['rounds']
    if ({r['candidate_id'] for r in first['rows'] if r['status'] == '2º turno'} !=
            {r['candidate_id'] for r in runoff['rows']} or
            [(r['party'], r['votes'], r['status']) for r in runoff['rows']] !=
            [('PT', 64256232, 'Eleito'), ('PL', 59826041, 'Não eleito')]):
        raise ValueError('Brazil presidential finalist or winner mismatch')
    return data


def build_brazil_2026(target, shell):
    data = load_data()
    root = target / ROUTE.lstrip('/')
    root.parent.mkdir(parents=True, exist_ok=True)
    sections = []
    display_status = {'2º turno': 'Advanced', 'Eleito': 'Elected', 'Não eleito': 'Not elected'}
    for item, anchor, label in zip(data['rounds'], ('first-round', 'runoff'), ('First round', 'Runoff'), strict=True):
        valid = item['valid_votes']
        rows = ''.join(f'<tr><th scope="row">{escape(r["name"])}</th><td>{escape(r["party"])}</td><td>{r["votes"]:,}</td><td>{100 * r["votes"] / valid:.2f}%</td><td>{display_status[r["status"]]}</td></tr>' for r in item['rows'])
        sections.append(f'''<section class="ct-section" id="{anchor}"><h2>{label} · {item["date"]}</h2>
<p><strong>{valid:,} valid votes</strong> of {item["ballots_cast"]:,} ballots cast · {item["blank"]:,} blank · {item["null_total"]:,} null</p>
<div class="ct-table-wrap" tabindex="0" role="region" aria-label="{label} result table">
<table><caption>National results including overseas votes</caption><thead><tr><th scope="col">Candidate</th><th scope="col">Party</th><th scope="col">Votes</th><th scope="col">Valid share</th><th scope="col">Outcome</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><a href="{escape(item["source"], quote=True)}">Official TSE national file</a></p></section>''')
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Brazil · National presidential results</p><h1>Presidential election, 2026</h1>
<p class="sub">Flávio Bolsonaro led the first round. Luiz Inácio Lula da Silva won the runoff by 4,430,191 votes.</p>
<nav aria-label="Brazil presidential results"><a href="/countries/bra">Brazil profile</a> · <a href="/timelines/bra">Election timeline</a> · <a href="/compare/bra">Compare elections</a></nav></header>
<p><a href="#first-round">First round</a> · <a href="#runoff">Runoff</a> · <a href="{ROUTE}.csv" download>Download CSV</a> · <a href="{ROUTE}.json">Download JSON</a></p>
{''.join(sections)}<section class="ct-section"><h2>Sources and scope</h2><p>Shares use valid votes only. In the first round, the null total includes 5,246 technical null votes. These national totals include overseas ballots; they do not provide state, municipal, or congressional results. <a href="{DATASET}">TSE’s 2026 results archive</a>.</p></section></div>'''
    css = '<link rel="stylesheet" href="/countries/profile-v2.css">'
    root.with_suffix('.html').write_text(shell('Brazil presidential election 2026 · Election Atlas', 'Official national results for both rounds of Brazil’s 2026 presidential election.', ROUTE, body, css), encoding='utf-8')
    root.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False) + '\n', encoding='utf-8')
    with root.with_suffix('.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(('round', 'date', 'candidate_id', 'candidate', 'party', 'votes', 'valid_votes', 'outcome', 'source_url'))
        for item in data['rounds']:
            for row in item['rows']:
                writer.writerow((item['round'], item['date'], row['candidate_id'], row['name'], row['party'], row['votes'], item['valid_votes'], display_status[row['status']], item['source']))
