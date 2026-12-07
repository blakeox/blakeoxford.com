"""Source-backed election profiles outside the existing Latin American datasets."""
from html import escape
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent


def build_world(target, page_shell):
    target = Path(target)
    result = json.loads((HERE / 'world' / 'angola-2022.json').read_text(encoding='utf-8'))
    parties = result['parties']
    if (type(result['valid']) is not int or result['valid'] <= 0 or
            sum(p['votes'] for p in parties) != result['valid'] or
            sum(p['seats'] for p in parties) != result['total_seats'] or
            result['valid'] + result['blank'] + result['invalid'] != result['ballots'] or
            any(type(p['votes']) is not int or p['votes'] < 0 or type(p['seats']) is not int or p['seats'] < 0
                or type(p['reported_share']) not in (int, float) or not math.isfinite(p['reported_share'])
                or abs(p['reported_share'] - 100 * p['votes'] / result['valid']) > .01 for p in parties)):
        raise ValueError('Angola election totals do not reconcile')
    for key in ('source', 'observation'):
        url = urlsplit(result[key])
        if url.scheme != 'https' or not url.netloc:
            raise ValueError('Invalid Angola source URL')
    rows = ''.join(f'<tr><th scope="row">{escape(p["name"])}</th><td>{p["votes"]:,}</td>'
                   f'<td>{p["reported_share"]:.2f}%</td><td>{p["seats"]}</td></tr>' for p in parties)
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/compare-countries">Compare countries</a><span aria-current="page">Angola</span></nav>
<header><p class="eyebrow">Portuguese-speaking world · Africa</p><h1>Angola</h1>
<p class="sub">Explore the 2022 national election. This initial profile contains one national result; subnational returns and other years are not yet indexed.</p></header>
<section class="panel world-panel" id="results"><h2>General election · 24 August 2022</h2>
<p>Voters chose party lists for the National Assembly. The head of the most-voted national list became president; this was not a separate presidential ballot.</p>
<dl class="world-stats"><div><dt>Registered electors</dt><dd>{result['registered']:,}</dd></div><div><dt>Ballots cast</dt><dd>{result['ballots']:,}</dd></div><div><dt>Valid votes</dt><dd>{result['valid']:,}</dd></div><div><dt>Assembly seats</dt><dd>{result['total_seats']}</dd></div></dl>
<div class="world-table" tabindex="0" role="region" aria-label="Angola national party results"><table><caption>Official final national party votes and seats</caption><thead><tr><th scope="col">Party or coalition</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th><th scope="col">Seats</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>Shares are as published by the electoral commission and use the {result['valid']:,} valid votes. Calculating shares from the published counts with conventional rounding gives P-NJANGO 0.43%, rather than the commission's 0.42%. The {result['blank']:,} blank and {result['invalid']:,} invalid ballots are excluded. Seats are the election allocation, not current party composition.</p>
<p>Opposition parties challenged the announced results; the Constitutional Court later dismissed an appeal brought by UNITA. The observation report describes the complaints and process; the result table does not assess those claims.</p>
<p><a href="{escape(result['source'], quote=True)}">National Electoral Commission: final tabulation</a> · <a href="{escape(result['observation'], quote=True)}">SADC election observation report</a> · <a href="/world/ago-2022.json">Download result JSON</a></p></section>'''
    folder = target / 'world'
    folder.mkdir(exist_ok=True)
    (folder / 'ago.html').write_text(page_shell('Angola · Election Atlas', 'Angola’s 2022 national election, official votes and seats.', '/world/ago', body, '<link rel="stylesheet" href="/world-v1.css">'), encoding='utf-8')
    (folder / 'ago-2022.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (target / 'world-v1.css').write_text((HERE / 'world' / 'world-v1.css').read_text(), encoding='utf-8')
