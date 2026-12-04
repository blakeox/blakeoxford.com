"""Build the Cuban municipal turnout comparison with sourced denominators."""
import csv
import json
from html import escape
from pathlib import Path

FIELDS = ('eligible', 'cast', 'valid', 'blank', 'null', 'delegatesAtReport')
CONTROLS = {
    2017: (8548608, 7610183, 6985877, 313958, 310348, 11415),
    2022: (8354717, 5728220, 5104588, 299089, 324543, 12422),
}
ROUTE = '/countries/cub/municipal'


def build_cuba_municipal(target, page_shell, views, assets):
    packet = json.loads(Path(__file__).with_name('cuba-participation.json').read_text())
    first, second = packet['cycles']
    names = {r['name'] for r in first['territories']}
    for cycle in (first, second):
        report = cycle['territories']
        if len(report) != 16 or len(names) != 16 or {r['name'] for r in report} != names:
            raise ValueError('Cuba municipal territory coverage does not reconcile')
        totals = tuple(sum(r[k] for r in report) for k in FIELDS)
        if totals != CONTROLS[cycle['year']] or totals != tuple(cycle['totals'][k] for k in FIELDS):
            raise ValueError('Cuba municipal published totals do not reconcile')
        for row in [*report, cycle['totals']]:
            if not 0 <= row['cast'] <= row['eligible'] or row['cast'] != sum(row[k] for k in ('valid', 'blank', 'null')):
                raise ValueError('Cuba municipal ballot counts do not reconcile')

    def compare(a, b):
        p, q = (100*r['cast']/r['eligible'] for r in (a,b))
        return (a.get('name','Cuba total'), p, q, q-p)

    latest = {r['name']:r for r in second['territories']}
    rows = sorted((compare(r, latest[r['name']]) for r in first['territories']),key=lambda x:(x[3],x[0]))
    national = compare(first['totals'], second['totals'])
    def tr(row):
        name,p,q,delta=row
        return f'<tr><th scope="row">{escape(name)}</th><td>{p:.2f}%</td><td>{q:.2f}%</td><td>{delta:+.2f} pp</td></tr>'

    body = f'''<div class="ct-page cu-local">
<nav class="ct-breadcrumb" aria-label="Breadcrumb"><a href="/countries">All countries</a><span aria-hidden="true">›</span><a href="/countries/cub">Cuba</a><span aria-hidden="true">›</span><span aria-current="page">Local elections</span></nav>
<header class="ct-hero"><p class="eyebrow">Cuba · Local elections</p><h1>Municipal election turnout</h1>
<p class="sub">Reported turnout fell from <strong>{national[1]:.2f}%</strong> in 2017 to <strong>{national[2]:.2f}%</strong> in 2022. It declined in all 16 territories, most in La Habana ({rows[0][3]:.2f} percentage points).</p>
{views}
<div class="ct-actions"><a download href="{ROUTE}.csv">Download ballot counts (CSV)</a><a href="{ROUTE}.json">Source data (JSON)</a></div></header>
<section class="panel cu-local-panel" aria-labelledby="cu-territories"><h2 id="cu-territories">Turnout by territory</h2>
<p>These are votes for municipal delegates, grouped by province or the special municipality of Isla de la Juventud. They are not votes for provincial governors or political parties.</p>
<div class="ct-table-wrap" role="region" aria-label="Territory turnout comparison" tabindex="0"><table><caption>Share of eligible voters who cast a ballot. Sorted by largest decline.</caption>
<thead><tr><th scope="col">Territory</th><th scope="col">2017</th><th scope="col">2022</th><th scope="col">Change</th></tr></thead>
<tbody>{''.join(map(tr, rows))}</tbody><tfoot>{tr(national)}</tfoot></table></div></section>
<section class="panel cu-local-panel"><h2>What the records show</h2>
<p>Turnout includes valid, blank and null ballots. The two reporting snapshots track seats and runoffs at different stages; do not add their counts across rounds. The published tables do not provide this comparison by party or municipality.</p>
<p>Municipal delegates are directly elected. The former provincial assemblies were also directly elected in 2018; under the current system, municipal delegates vote on presidential nominees for provincial governor.</p>
<ul><li><a href="{escape(first['source'], quote=True)}">2017 election commission table</a></li>
<li><a href="{escape(second['source'], quote=True)}">2022 election commission table</a></li></ul></section></div>'''
    destination = target / 'countries' / 'cub'
    destination.mkdir(parents=True, exist_ok=True)
    (destination / 'municipal.html').write_text(page_shell('Municipal election turnout · Cuba',
        'Compare reported Cuban municipal election turnout in 2017 and 2022 across 16 territories.',
        ROUTE, body, '<link rel="stylesheet" href="/countries/profile-v2.css">' + assets + '<link rel="stylesheet" href="/countries/cub/municipal-v1.css">'), encoding='utf-8')
    (destination / 'municipal-v1.css').write_text(
        '.cu-local-panel{margin-block:1.5rem;padding:clamp(.75rem,3vw,1.5rem)}'
        '.cu-local .ct-table-wrap{max-inline-size:100%;overflow-x:auto}'
        '.cu-local table{width:100%;min-width:0;font-size:clamp(.78rem,3vw,1rem);border-collapse:collapse;font-variant-numeric:tabular-nums}'
        '.cu-local caption{text-align:left;padding-block:.65rem}'
        '.cu-local th,.cu-local td{padding:.45rem .25rem;border-block-end:1px solid currentColor}'
        '.cu-local th:first-child{text-align:left}.cu-local td,.cu-local th:not(:first-child){text-align:right}'
        '.cu-local td{white-space:nowrap}.cu-local tfoot{font-weight:700}', encoding='utf-8')
    (destination / 'municipal.json').write_text(json.dumps(packet, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (destination / 'municipal.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(('year','territory',*FIELDS,'turnout_percent'))
        for cycle in (first, second):
            for row in cycle['territories']:
                writer.writerow((cycle['year'],row['name'],*(row[k] for k in FIELDS),f"{row['cast']/row['eligible']*100:.2f}"))
