"""Render Peru's official 2026 runoff roster and certified 2022 winners separately."""
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).with_name('peru-governors.json')
HISTORY = Path(__file__).with_name('peru-governors-2022.json')
ROUTE = '/countries/per/governors'


def render_history(archive, constituencies):
    history = json.loads(HISTORY.read_text(encoding='utf-8'))
    historic_archive = archive.with_name(archive.name + '-2022')
    historic_archive.with_suffix('.json').write_bytes(HISTORY.read_bytes())
    names = {code: name for code, name, _ in constituencies}
    rows = []
    with historic_archive.with_suffix('.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(('constituency_code', 'constituency', 'election_date', 'certified_winner',
                         'winning_organization', 'winner_share_pct', 'runner_up_organization',
                         'runner_up_share_pct', 'first_round_leader_lost', 'share_precision',
                         'share_note', 'certification_source', 'shares_source'))
        for result in history['results']:
            name = names[result['code']]
            writer.writerow((result['code'], name, history['election_date'], result['winner'],
                             result['winning_organization'], result['winner_share_pct'],
                             result['runner_up_organization'], result['runner_up_share_pct'],
                             result['first_round_leader_lost'], history['share_precision'],
                             result['share_note'], history['certification_source'], history['shares_source']))
            shares = [f'{result[key]:.1f}%' if result[key] is not None else 'See Callao note'
                      for key in ('winner_share_pct', 'runner_up_share_pct')]
            change = 'Yes' if result['first_round_leader_lost'] else 'No'
            rows.append(f'<tr><th scope="row">{escape(name)}</th><td>{escape(result["winner"])}</td>'
                        f'<td>{escape(result["winning_organization"])}</td><td>{shares[0]}</td>'
                        f'<td>{escape(result["runner_up_organization"])}</td><td>{shares[1]}</td>'
                        f'<td>{change}</td></tr>')
    changed = sum(row['first_round_leader_lost'] for row in history['results'])
    callao_note = next(row['share_note'] for row in history['results'] if row['code'] == 'cal')
    return f'''<section class="ct-section" aria-labelledby="results-2022">
<h2 id="results-2022">December 4, 2022 · Certified runoff winners</h2>
<p>The first-round leader lost in {changed} of the {len(rows)} runoffs. Somos Perú won all five runoffs it contested. Those are results for the party label, not necessarily the same candidates or coalitions across elections.</p>
<p>Winners are certified by JNE. Percentages are shares of valid votes, rounded to one decimal as published by ONPE; exact vote counts are not included.</p>
<div class="ct-table-wrap ct-table" role="region" aria-label="2022 certified runoff results" tabindex="0"><table>
<caption>Certified 2022 winners and published finalist vote shares</caption><thead><tr>
<th scope="col">Constituency</th><th scope="col">Elected governor</th><th scope="col">Winning organization</th>
<th scope="col">Winner share</th><th scope="col">Runner-up organization</th><th scope="col">Runner-up share</th>
<th scope="col">First-round leader lost?</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>
<p><strong>Callao:</strong> {escape(callao_note)}</p>
<p><a href="{escape(history['certification_source'], quote=True)}">JNE Resolution 0005-2023-JNE</a> ·
<a href="{escape(history['shares_source'], quote=True)}">ONPE analysis (Table 3)</a> ·
<a href="{ROUTE}-2022.csv" download>Download 2022 results CSV</a> ·
<a href="{ROUTE}-2022.json">View 2022 data and sources (JSON)</a></p></section>'''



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
    history = render_history(archive, data['constituencies'])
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
<p class="sub">Compare the official 2026 runoff roster with certified 2022 runoff results.</p>{nav}
<p><a href="#per-runoff">2026 runoff roster</a> · <a href="#results-2022">2022 runoff results</a></p></header>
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
<a href="{escape(old['runoff_data'], quote=True)}">2022 runoff data</a>.</p></section>{history}</div>'''
    archive.with_suffix('.html').write_text(shell(
        'Peru regional governor elections', 'Official runoff roster and 2022 comparison for Peru.',
        ROUTE, body, assets + '<link rel="stylesheet" href="/countries/profile-v2.css"><link rel="stylesheet" href="/governors-v1.css">'), encoding='utf-8')
