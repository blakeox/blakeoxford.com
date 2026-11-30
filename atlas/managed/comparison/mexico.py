"""Render Mexico's source-backed, same-stage federal-entity comparison."""
import csv
from html import escape
import json
from pathlib import Path

from comparison.aggregate_mexico import MORENA, TICKETS, YEARS, state_url

HERE = Path(__file__).resolve().parent
METRICS = {'turnout': 'Presidential turnout', 'morena-led': 'Morena-led presidential ticket vote share'}
SOURCES = [
    {'year': '2018', 'date': '2018-07-01', 'url': 'https://computos2018.ine.mx/', 'label': 'INE district counts · 2018'},
    {'year': '2024', 'date': '2024-06-02', 'url': 'https://computos2024.ine.mx/presidencia/nacional/candidatura', 'label': 'INE district counts · 2024'},
    {'url': 'https://igualdad.ine.mx/wp-content/uploads/2025/01/INFOGRAFIA_Resultados_Computos_2024.pdf', 'label': 'INE national tally cross-check · 2024'},
]
NOTICE = 'Official INE district counts, aggregated by federal entity, not preliminary PREP returns.'
METHOD = ('The 32 federal entities are matched using INE identifiers and names. Federal electoral districts were '
          'redrawn between these elections and are not matched here. Turnout is all counted ballots divided by '
          'INE’s list of registered voters for the counted returns. Candidate shares use all counted ballots, '
          'including invalid ballots and votes for unregistered candidates, to match the INE displays. Counts include '
          'votes from abroad as assigned in the INE totals. Changes are 2024 minus 2018 in percentage points. '
          'The Morena-led tickets share Morena and PT, but have different candidates and coalition partners; the '
          'change is not a measure of support for Morena alone and does not track individual voters.')


def pct(n, d):
    return 100 * n / d


def comparisons(years):
    out = {}
    for metric, field, base in [('turnout', 'ballots', 'registeredReported'), ('morena-led', 'morenaLedVotes', 'ballots')]:
        a, b = [pct(years[y][field], years[y][base]) for y in YEARS]
        out[metric] = {YEARS[0]: round(a, 6), YEARS[1]: round(b, 6), 'changePp': round(b - a, 6)}
    return out


def inputs():
    raw = json.loads((HERE / 'mexico-ine.json').read_text(encoding='utf-8'))
    assert set(raw) == {str(i) for i in range(1, 33)}
    rows = []
    for entity, items in raw.items():
        assert items['2018']['name'] == items['2024']['name']
        name = 'Estado de México' if entity == '15' else items['2024']['name'].title().replace(' De ', ' de ')
        years = {}
        for year, obj in items.items():
            ballots, registered, tallies = obj['ballots'], obj['registered'], obj['tallies']
            assert sum(tallies.values()) == ballots and 0 < ballots <= registered
            tickets = [
                {'candidate': name, 'party': ticket, 'votes': tallies[k], 'sharePct': round(pct(tallies[k], ballots), 6)}
                for k, (name, ticket) in sorted(TICKETS[year].items(), key=lambda pair: -tallies[pair[0]])
            ]
            years[year] = {'ballots': ballots, 'registeredReported': registered, 'morenaLedVotes': tallies[MORENA[year]],
                           'tickets': tickets, 'other': {k: tallies[k] for k in tallies.keys() - TICKETS[year].keys()},
                           'sourceUrl': state_url(year, entity), 'sourceSha256': obj['sha256']}
        rows.append({'id': entity, 'name': name, 'years': years, 'metrics': comparisons(years)})
    summary = {y: {k: sum(r['years'][y][k] for r in rows) for k in ('ballots', 'registeredReported', 'morenaLedVotes')} for y in YEARS}
    assert summary['2018']['ballots'] == 56_611_027 and summary['2018']['morenaLedVotes'] == 30_113_483
    assert summary['2024']['ballots'] == 60_115_184 and summary['2024']['morenaLedVotes'] == 35_924_519
    return {'country': 'Mexico', 'countryCode': 'MEX', 'round': 'single', 'geography': 'federal_entity',
            'notice': NOTICE, 'method': METHOD, 'sources': SOURCES, 'metrics': METRICS, 'districts': rows,
            'national': {'years': summary, 'metrics': comparisons(summary)}}


def signed(v):
    return f'{v:+.2f} pp' if abs(v) >= .005 else '0.00 pp'


def build_mexico(target, page_shell, views='', view_assets=''):
    data = inputs()
    (target / 'compare-mexico.json').write_text(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n', encoding='utf-8')
    with (target / 'compare-mexico.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['entity_id', 'entity', 'series', 'value_2018_pct', 'value_2024_pct', 'change_pp',
                         'registered_2018', 'registered_2024', 'ballots_2018', 'ballots_2024', 'morena_led_votes_2018',
                         'morena_led_votes_2024', 'source_2018', 'source_2024'])
        for r in data['districts']:
            for series, m in r['metrics'].items():
                writer.writerow([r['id'], r['name'], series, m['2018'], m['2024'], m['changePp'],
                                 *[r['years'][y][k] for k in ('registeredReported', 'ballots', 'morenaLedVotes', 'sourceUrl') for y in YEARS]])
    tables, panels = [], []
    for metric, label in METRICS.items():
        records = []
        for r in data['districts']:
            m = r['metrics'][metric]
            link = f'<a href="#district-{r["id"]}">{escape(r["name"])}</a>'
            records.append(f'<tr data-mx-change="{m["changePp"]}"><th scope="row">{link}</th><td>{m["2018"]:.2f}%</td><td>{m["2024"]:.2f}%</td><td>{signed(m["changePp"])}</td></tr>')
        n = data['national']['metrics'][metric]
        national_line = f'<p>National: <strong>{n["2018"]:.2f}% → {n["2024"]:.2f}%</strong> ({signed(n["changePp"])})</p>'
        tables.append(f'<section class="panel cmp-table" id="{metric}" aria-labelledby="{metric}-heading"><h2 id="{metric}-heading">{label}</h2>{national_line}'
                      f'<div class="cmp-scroll" tabindex="0" role="region" aria-label="{label} by federal entity"><table><thead><tr>'
                      '<th scope="col">Federal entity</th><th scope="col">2018</th><th scope="col">2024</th><th scope="col"><span>Change</span><button type="button" data-mx-sort hidden>Change</button></th>'
                      f'</tr></thead><tbody>{"".join(records)}</tbody></table></div></section>')
    for r in data['districts']:
        blocks = []
        for y in YEARS:
            ob = r['years'][y]
            tickets = ''.join(f'<li><span>{escape(t["candidate"])} · {escape(t["party"])}</span><strong>{t["sharePct"]:.2f}%</strong></li>' for t in ob['tickets'])
            other = f'<p>{ob["other"]["VN"]:,} invalid ballots · {ob["other"]["CNR"]:,} votes for unregistered candidates'
            if 'CI_39987' in ob['other']:
                other += f' · {ob["other"]["CI_39987"]:,} marks for withdrawn candidate Margarita Zavala'
            blocks.append(f'<div><h3>{y}</h3><p><strong>{ob["ballots"]:,}</strong> ballots · {ob["registeredReported"]:,} registered on counted returns</p>'
                          f'<ul>{tickets}</ul>{other}</p><p><a href="{ob["sourceUrl"]}">INE entity totals · {y}</a></p></div>')
        panels.append(f'<article class="panel cmp-district" id="district-{r["id"]}"><h2 tabindex="-1">{escape(r["name"])}</h2><div class="cmp-years">{"".join(blocks)}</div></article>')
    options = ''.join(f'<option value="{r["id"]}">{escape(r["name"])}</option>' for r in data['districts'])
    jumps = ''.join(f'<a data-mx-jump="{r["id"]}" href="#district-{r["id"]}" hidden>View entity results</a>'
                    for r in data['districts'])
    sources = ''.join(f'<li><a href="{s["url"]}">{s["label"]}</a></li>' for s in SOURCES)
    body = f'''
<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/countries">Countries</a><a href="/countries/mex">Mexico</a><span aria-current="page">Compare elections</span></nav>
<header><p class="eyebrow">Mexico · Presidential general elections</p><h1>Compare Mexico’s 2018 and 2024 elections</h1>
<p class="sub">See how turnout and support for the Morena-led ticket changed across all 32 federal entities.</p>
<p class="cmp-notice">{NOTICE} <a href="#compare-method">Sources and method</a></p></header>
{views}
<p><a href="#turnout">Turnout</a> · <a href="#morena-led">Morena-led ticket</a> · <a href="#cmp-details">Entity details</a> · <a href="/compare">Compare Argentina</a></p>
<div data-mx-controls class="cmp-controls panel" hidden><div class="cmp-field"><label for="mx-entity">Federal entity</label>
<select id="mx-entity"><option value="">Choose a federal entity</option>{options}</select></div>
{jumps}</div>
<div class="cmp-layout">{"".join(tables)}</div>
<section id="compare-method" class="panel cmp-method"><h2>Sources and method</h2><p>{METHOD}</p><ul>{sources}</ul>
<p><a download href="/compare-mexico.csv">Download comparison CSV</a> · <a href="/compare-mexico.json">Full results JSON</a></p></section>
<section id="cmp-details" aria-label="Federal entity details">{"".join(panels)}</section>'''
    folder = target / 'compare'
    folder.mkdir(exist_ok=True)
    (folder / 'mex.html').write_text(page_shell('Compare elections in Mexico · Election Atlas',
         'Compare Mexico’s 2018 and 2024 presidential elections by federal entity.', '/compare/mex', body,
         '<link rel="stylesheet" href="/compare-v1.css"><script defer src="/compare-v1.js"></script>' + view_assets), encoding='utf-8')
