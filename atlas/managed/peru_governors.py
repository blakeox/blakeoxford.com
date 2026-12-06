"""Render Peru's official regional governor runoff roster without implying results."""
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).with_name('peru-governors.json')
ROUTE = '/countries/per/governors'


def build_peru_governors(target, shell, nav, assets):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    archive = target / ROUTE.lstrip('/')
    archive.parent.mkdir(parents=True, exist_ok=True)
    archive.with_suffix('.json').write_bytes(DATA.read_bytes())
    with archive.with_suffix('.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(('constituency_code', 'constituency', 'runoff_2022', 'runoff_2026',
                         'organization_1_2026', 'organization_2_2026', 'source_2026'))
        for code, name, parties in data['constituencies']:
            writer.writerow((code, name, code in data['historical_2022']['runoff_codes'],
                             bool(parties), *(parties or ['', '']), data['roster_source']))
    rows = []
    old = data['historical_2022']
    runoffs = [r for r in data['constituencies'] if r[2]]
    for code, name, parties in runoffs:
        rows.append(f'<tr id="region-{escape(code)}"><th scope="row">{escape(name)}</th>'
                    + ''.join(f'<td>{escape(p)}</td>' for p in parties)
                    + f'<td>{"Yes" if code in old["runoff_codes"] else "No"}</td></tr>')
    first_round = ', '.join(escape(name) for _, name, parties in data['constituencies'] if not parties)
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Peru · Regional elections</p>
<h1>Regional governor elections</h1>
<p class="sub">Which regions needed a runoff in 2026, and how that compares with 2022.</p>{nav}</header>
<section class="ct-section" aria-labelledby="per-runoff"><h2 id="per-runoff">December 6, 2026 · Official runoff roster</h2>
<p>{len(runoffs)} of 25 constituencies went to a runoff because no ticket reached 30% of valid votes on October 4. The other {25-len(runoffs)} did not go to a runoff.</p>
<p>This is the official roster, <strong>not a results table</strong>. Organizations are in the order published by JNE, not ranked by votes. ONPE reporting and JEE/JNE proclamations are separate steps.</p>
<p><a href="{escape(data['roster_source'], quote=True)}">JNE Resolution 4844-2026-JNE</a> ·
<a href="{escape(data['onpe_election'], quote=True)}">ONPE election information</a> ·
<a href="{ROUTE}.csv" download>Download constituency CSV</a> · <a href="{ROUTE}.json">View data and sources (JSON)</a></p>
<div class="ct-table-wrap ct-table" role="region" aria-label="Official runoff roster" tabindex="0"><table>
<caption>Regional governor and vice-governor tickets by organization</caption><thead><tr>
<th scope="col">Constituency</th><th scope="col">Organization 1</th><th scope="col">Organization 2</th>
<th scope="col">Also a runoff in 2022?</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p><strong>No runoff in 2026:</strong> {first_round}.</p>
<p>Lima Region is Lima Provincias, not metropolitan Lima. Callao is a separate constituency.</p></section>
<section class="ct-section"><h2>2022 comparison</h2>
<p>In 2022, nine constituencies went to the December 4 runoff and 16 did not. The 2026 roster overlaps the 2022 runoff roster in {sum(code in old['runoff_codes'] for code, _, _ in runoffs)} constituencies. This comparison measures where another round was required, not changes in party vote share.</p>
<p><a href="{escape(old['onpe_confirmation'], quote=True)}">ONPE 2022 runoff count announcement</a> ·
<a href="{escape(old['first_round_data'], quote=True)}">2022 first-round data</a> ·
<a href="{escape(old['runoff_data'], quote=True)}">2022 runoff data</a>. Historical vote totals have not yet been transcribed in Atlas.</p></section></div>'''
    archive.with_suffix('.html').write_text(shell(
        'Peru regional governor elections', 'Official runoff roster and 2022 comparison for Peru.',
        ROUTE, body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/governors-v1.css">'), encoding='utf-8')
