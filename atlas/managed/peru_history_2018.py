"""Publish the December 2018 outcome and October context without mixing rounds."""
import csv
from html import escape
import json
from pathlib import Path

from peru_turnout import turnout_payload, turnout_pct

DATA = Path(__file__).with_name('peru-governors-2018.json')


def historical_payload(constituencies):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    codes = {code for code, _, _ in constituencies}
    if len(data['regions']) != 15 or not data['regions'].keys() <= codes:
        raise ValueError('Unexpected 2018 runoff scope')
    rows = []
    for code, name, _ in constituencies:
        if code not in data['regions']:
            continue
        registered, cast, winner, candidates = data['regions'][code]
        if not (0 < cast <= registered and len(candidates) == 2 and winner in (0, 1)
                and 0 < candidates[1][2] < candidates[0][2] < 30):
            raise ValueError(f'Invalid 2018 runoff evidence for {code}')
        finalists = [dict(name=n, organization=o, first_round_valid_share_pct=p)
                     for n, o, p in candidates]
        rows.append(dict(constituency_code=code, constituency=name, registered=registered,
                         ballots_cast=cast, turnout_pct=turnout_pct(cast, registered),
                         winner=finalists[winner], runner_up=finalists[1 - winner],
                         first_round_leader_lost=winner == 1))
    registered = sum(r['registered'] for r in rows)
    cast = sum(r['ballots_cast'] for r in rows)
    if (registered, cast, sum(data['aggregate_ballot_categories'].values())) != (9054894, 6453719, 6453719):
        raise ValueError('2018 turnout does not reconcile to ONPE controls')
    old = {r['constituency_code']: r for r in turnout_payload(constituencies)['constituencies']
           if r['registered_2022'] is not None}
    matched = [r for r in rows if r['constituency_code'] in old]
    older_cast, older_reg = (sum(r[k] for r in matched) for k in ('ballots_cast', 'registered'))
    newer_cast, newer_reg = (sum(old[r['constituency_code']][k] for r in matched)
                             for k in ('ballots_cast_2022', 'registered_2022'))
    return {k: v for k, v in data.items() if k != 'regions'} | dict(
        methodology='October shares use first-round valid votes. December turnout includes blank and null ballots. '
                    'Finalist shares for December are not provided. Matched rates pool ballots and registers.',
        all_runoffs=dict(registered=registered, ballots_cast=cast, turnout_pct=turnout_pct(cast, registered)),
        matched_2022=dict(codes=[r['constituency_code'] for r in matched],
                          registered_2018=older_reg, ballots_cast_2018=older_cast,
                          turnout_pct_2018=turnout_pct(older_cast, older_reg),
                          registered_2022=newer_reg, ballots_cast_2022=newer_cast,
                          turnout_pct_2022=turnout_pct(newer_cast, newer_reg)),
        results=rows)


def render_2018(archive, constituencies, route):
    data = historical_payload(constituencies)
    out = archive.with_name(archive.name + '-2018')
    out.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    fields = ('constituency_code', 'constituency', 'registered', 'ballots_cast', 'turnout_pct')
    with out.with_suffix('.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow((*fields, 'first_round_date', 'runoff_date', 'winner', 'winner_organization',
                         'winner_october_first_round_valid_share_pct', 'runner_up', 'runner_up_organization',
                         'runner_up_october_first_round_valid_share_pct', 'first_round_leader_lost',
                         'certification_source', 'first_round_source', 'turnout_source'))
        for row in data['results']:
            writer.writerow((*[row[k] for k in fields], data['first_round_date'], data['election_date'],
                             *row['winner'].values(), *row['runner_up'].values(), row['first_round_leader_lost'],
                             *[data['sources'][k] for k in ('certification', 'first_round', 'turnout')]))

    def candidate(c):
        return (f'<strong>{escape(c["name"])}</strong><br>{escape(c["organization"])}'
                f'<br>October: {c["first_round_valid_share_pct"]:.2f}%')

    rows = ''.join(f'<tr><th scope="row">{escape(r["constituency"])}</th>'
                   f'<td>{candidate(r["winner"])}</td><td>{candidate(r["runner_up"])}</td>'
                   f'<td>{r["turnout_pct"]:.2f}%<br>{r["ballots_cast"]:,} of {r["registered"]:,}</td></tr>'
                   for r in data['results'])
    full, matched, sources = data['all_runoffs'], data['matched_2022'], data['sources']
    losses = sum(r['first_round_leader_lost'] for r in data['results'])
    return f'''<section class="ct-section" aria-labelledby="results-2018">
<h2 id="results-2018">December 9, 2018 · Certified runoff winners</h2>
<p>The October leader lost in {losses} of 15 regional runoffs. The percentages beside the finalists are their <strong>October first-round shares</strong>, not the December runoff margins.</p>
<p>December turnout was {full["turnout_pct"]:.2f}% ({full["ballots_cast"]:,} of {full["registered"]:,} registered voters). A national referendum took place the same day.</p>
<p>In the six constituencies with runoffs in both 2018 and 2022, combined turnout went from {matched["turnout_pct_2018"]:.2f}% to {matched["turnout_pct_2022"]:.2f}%.</p>
<div class="ct-table-wrap ct-table" role="region" aria-label="2018 certified runoff winners" tabindex="0"><table>
<caption>December runoff outcome and turnout, with October first-round candidate shares</caption>
<thead><tr><th scope="col">Constituency</th><th scope="col">December winner</th><th scope="col">December runner-up</th>
<th scope="col">December turnout</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><a href="{escape(sources["scope"], quote=True)}">Runoff decree</a> ·
<a href="{escape(sources["certification"], quote=True)}">JNE certification (Article 1)</a> ·
<a href="{escape(sources["first_round"], quote=True)}">ONPE finalist guide</a> ·
<a href="{escape(sources["turnout"], quote=True)}">ONPE turnout (Table 5)</a> ·
<a href="{route}-2018.csv" download>Download 2018 CSV</a> · <a href="{route}-2018.json">View 2018 JSON</a></p></section>'''
