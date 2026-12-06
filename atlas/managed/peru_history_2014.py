"""Certified December 2014 regional presidents, results and matched turnout."""
import csv
from html import escape
import json
from pathlib import Path

from peru_history_2018 import historical_payload
from peru_turnout import turnout_payload, turnout_pct

DATA = Path(__file__).with_name('peru-governors-2014.json')


def render_2014(archive, constituencies, route):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    names = {code: name for code, name, _ in constituencies}
    cohort = ('lim', 'pas')
    results = data['results']
    codes = {r['code'] for r in results}
    if (len(results) != 14 or len(codes) != 14 or not codes <= names.keys()
            or {r['code'] for r in results if r['credentials_reserved_at_certification']} != {'anc'}):
        raise ValueError('Unexpected 2014 runoff scope or credentials status')
    for r in results:
        if not (0 < r['runner_up_votes'] < r['winner_votes']
                and r['winner_votes'] + r['runner_up_votes'] == r['valid']
                and r['valid'] + r['blank'] + r['null_votes'] == r['cast']
                and min(r['blank'], r['null_votes']) >= 0 and r['cast'] <= r['registered']):
            raise ValueError(f'2014 ballot counts do not reconcile: {r["code"]}')
        r['constituency'] = names[r['code']]
        r['winner_valid_share_pct'] = turnout_pct(r['winner_votes'], r['valid'])
        r['margin_pp'] = turnout_pct(r['winner_votes'] - r['runner_up_votes'], r['valid'])
        r['turnout_pct'] = turnout_pct(r['cast'], r['registered'])
    totals = {k: sum(r[k] for r in results) for k in ('registered', 'cast', 'valid', 'blank', 'null_votes')}
    if tuple(totals.values()) != (7635475, 5793729, 4940552, 83542, 769635):
        raise ValueError('2014 runoff totals do not match ONPE')
    totals['turnout_pct'] = turnout_pct(totals['cast'], totals['registered'])
    hist = historical_payload(constituencies)['results']
    comparison = turnout_payload(constituencies)['constituencies']
    trend = {}
    for year, rows, code_key, cast_key, reg_key in [
        (2014, results, 'code', 'cast', 'registered'),
        (2018, hist, 'constituency_code', 'ballots_cast', 'registered'),
        (2022, comparison, 'constituency_code', 'ballots_cast_2022', 'registered_2022'),
    ]:
        selected = {r[code_key]: r for r in rows if r[code_key] in cohort}
        if selected.keys() != set(cohort):
            raise ValueError(f'Missing {year} matched runoff')
        cast = sum(r[cast_key] for r in selected.values())
        registered = sum(r[reg_key] for r in selected.values())
        trend[str(year)] = dict(ballots_cast=cast, registered=registered,
                                turnout_pct=turnout_pct(cast, registered))
    data['totals'] = totals
    data['matched_history'] = dict(codes=list(cohort), by_year=trend)
    data['methodology'] = ('Winner share and margin use valid votes only. Turnout includes blank and null ballots. '
                           'Matched turnout pools ballots and registered voters in Lima Provincias and Pasco. '
                           'The runner-up is identified by organization, not candidate.')
    out = archive.with_name(archive.name + '-2014')
    out.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    fields = tuple(results[0])
    with out.with_suffix('.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(('election_date', 'office', *fields, 'results_source', 'certification_source', 'organizations_source'))
        for r in results:
            writer.writerow((data['election_date'], data['office'], *(r[k] for k in fields),
                             *(data['sources'][k] for k in ('results', 'certification', 'organizations'))))

    def row(r):
        status = '<br>Credentials initially withheld' if r['credentials_reserved_at_certification'] else ''
        return (f'<tr><th scope="row">{escape(r["constituency"])}</th>'
                f'<td><strong>{escape(r["winner"])}</strong><br>{escape(r["winning_organization"])}{status}</td>'
                f'<td>{escape(r["opposing_organization"])}</td>'
                f'<td>{r["winner_votes"]:,} to {r["runner_up_votes"]:,}<br>{r["margin_pp"]:.2f} pp</td>'
                f'<td>{r["turnout_pct"]:.2f}%<br>{r["cast"]:,} of {r["registered"]:,}</td></tr>')

    sources = {k: escape(v, quote=True) for k, v in data['sources'].items()}
    parties = sum(r['winner_organization_type'] == 'National party' for r in results)
    values = ', '.join(f'{v["turnout_pct"]:.2f}% in {y}' for y, v in trend.items())
    return f'''<section class="ct-section" aria-labelledby="results-2014">
<h2 id="results-2014">December 7, 2014 · Certified runoff results</h2>
<p>These 14 runoffs elected regional presidents, the office now called regional governor. National parties won {parties}; regional movements won {len(results)-parties}.</p>
<p>Turnout was {totals["turnout_pct"]:.2f}% ({totals["cast"]:,} of {totals["registered"]:,} registered voters).
In Lima Provincias and Pasco, which held runoffs in all three years, combined turnout was {values}.</p>
<div class="ct-table-wrap ct-table" role="region" aria-label="2014 certified runoff results" tabindex="0"><table>
<caption>Certified winners, opposing organizations, vote margins and turnout</caption>
<thead><tr><th scope="col">Constituency</th><th scope="col">Elected</th><th scope="col">Runner-up organization</th>
<th scope="col">Valid votes and margin</th><th scope="col">Turnout</th></tr></thead>
<tbody>{''.join(map(row, results))}</tbody></table></div>
<p>Margins are percentage points of valid votes. Turnout includes blank and null ballots. JNE declared the Áncash winner elected but temporarily withheld credentials in the closing resolution.</p>
<p><a href="{sources["results"]}">ONPE official counts</a> · <a href="{sources["certification"]}">JNE certification (Articles 1–2)</a> ·
<a href="{sources["organizations"]}">ONPE organization types (Table 4.3)</a> ·
<a href="{route}-2014.csv" download>Download 2014 CSV</a> · <a href="{route}-2014.json">View 2014 JSON</a></p></section>'''
