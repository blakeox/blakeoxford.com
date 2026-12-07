"""Peru's first regional runoff cycle, with exact ballot and register counts."""
import csv
from html import escape
import json
from pathlib import Path

from peru_history_2014 import DATA as DATA_2014
from peru_history_2018 import historical_payload
from peru_turnout import turnout_payload, turnout_pct

DATA = Path(__file__).with_name('peru-governors-2010.json')
CODES = {'ama', 'aya', 'huc', 'ica', 'lam', 'lim', 'mdd', 'pas', 'pun', 'tum'}
CONTROL = dict(valid=2864976, blank=33448, null_votes=228329, cast=3126753,
               registered=4058821, male_registered=2037216, female_registered=2021605)


def render_2010(archive, constituencies, route):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    names = {code: name for code, name, _ in constituencies}
    names['lim'] = 'Lima Provincias'
    rows = data['results']
    if len(rows) != 10 or {r['code'] for r in rows} != CODES or not CODES <= names.keys():
        raise ValueError('Unexpected 2010 runoff scope')
    totals = {k: sum(r[k] for r in rows) for k in CONTROL}
    if totals != CONTROL or totals != data['totals']:
        raise ValueError('2010 totals do not match ONPE controls')
    for r in rows:
        if not (0 < r['runner_up_votes'] < r['winner_votes']
                and r['winner_votes'] + r['runner_up_votes'] == r['valid']
                and r['valid'] + r['blank'] + r['null_votes'] == r['cast']
                and 0 <= min(r['blank'], r['null_votes']) and r['cast'] <= r['registered']
                and min(r['male_registered'], r['female_registered']) > 0
                and r['male_registered'] + r['female_registered'] == r['registered']
                and min(r['winner_first_round_votes'], r['runner_up_first_round_votes']) > 0):
            raise ValueError(f'2010 ballot or register totals do not reconcile: {r["code"]}')
        if r.pop('name') != names[r['code']]:
            raise ValueError(f'2010 constituency name mismatch: {r["code"]}')
        r['constituency'] = names[r['code']]
        r['first_round_lead_reversed'] = r['winner_first_round_votes'] < r['runner_up_first_round_votes']
        r['winner_valid_share_pct'] = turnout_pct(r['winner_votes'], r['valid'])
        r['margin_pp'] = turnout_pct(r['winner_votes'] - r['runner_up_votes'], r['valid'])
        r['turnout_pct'] = turnout_pct(r['cast'], r['registered'])
        r['results_source'] = data['sources']['results'].split('#')[0] + f'#page={r["source_page"]}'
    totals['turnout_pct'] = turnout_pct(totals['cast'], totals['registered'])
    previous = json.loads(DATA_2014.read_text(encoding='utf-8'))['results']
    rest = historical_payload(constituencies)['results']
    recent = turnout_payload(constituencies)['constituencies']
    cycle_rows = [(2010, rows, 'code', 'cast', 'registered'),
                  (2014, previous, 'code', 'cast', 'registered'),
                  (2018, rest, 'constituency_code', 'ballots_cast', 'registered'),
                  (2022, recent, 'constituency_code', 'ballots_cast_2022', 'registered_2022')]
    cohort = sorted(set.intersection(*({r[code] for r in records if r[cast] is not None}
                                       for _, records, code, cast, _ in cycle_rows)))
    if cohort != ['lim', 'pas']:
        raise ValueError('Unexpected matched regional cohort')
    trend = {}
    for year, records, code, cast, reg in cycle_rows:
        selected = [r for r in records if r[code] in cohort]
        ballots = sum(r[cast] for r in selected)
        registered = sum(r[reg] for r in selected)
        trend[str(year)] = dict(ballots_cast=ballots, registered=registered,
                                turnout_pct=turnout_pct(ballots, registered))
    reversed_leads = [r['constituency'] for r in rows if r['first_round_lead_reversed']]
    data['totals'] = totals
    data['matched_history'] = dict(codes=cohort, by_year=trend)
    data['methodology'] = ('Vote shares and margins use valid votes. Turnout includes blank and null ballots. '
                           'Male and Female describe registration, not voters or votes. Matched turnout '
                           'pools totals for Lima Provincias and Pasco, not an average of rates.')
    out = archive.with_name(archive.name + '-2010')
    out.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    fields = tuple(rows[0])
    with out.with_suffix('.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(('election_date', 'office', *fields, 'register_source', 'jne_closeout_source'))
        for r in rows:
            writer.writerow((data['election_date'], data['office'], *(r[k] for k in fields),
                             data['sources']['register'], data['sources']['jne_closeout']))

    def row(r):
        return (f'<tr><th scope="row"><a href="{escape(r["results_source"], quote=True)}">'
                f'{escape(r["constituency"])}</a></th>'
                f'<td><strong>{escape(r["winner"])}</strong><br>{escape(r["winning_organization"])}</td>'
                f'<td>{escape(r["opposing_organization"])}</td>'
                f'<td>{r["winner_votes"]:,} to {r["runner_up_votes"]:,}<br>{r["margin_pp"]:.2f} pp</td>'
                f'<td>{r["turnout_pct"]:.2f}%<br>{r["cast"]:,} of {r["registered"]:,}</td></tr>')

    sources = {k: escape(v, quote=True) for k, v in data['sources'].items()}
    reversal_names = ', '.join(map(escape, reversed_leads[:-1])) + ' and ' + escape(reversed_leads[-1])
    values = ', '.join(f'{v["turnout_pct"]:.2f}% in {y}' for y, v in trend.items())
    change = trend['2010']['turnout_pct'] - trend['2022']['turnout_pct']
    additional = trend['2022']['ballots_cast'] - trend['2010']['ballots_cast']
    return f'''<section class="ct-section" aria-labelledby="results-2010">
<h2 id="results-2010">December 5, 2010 · Regional runoff results</h2>
<p>Peru held regional runoffs for the first time after a <a href="{sources["law"]}">2009 law</a> set a 30% first-round threshold. These ten races elected regional presidents, the office now called regional governor.</p>
<p>Turnout was {totals["turnout_pct"]:.2f}% ({totals["cast"]:,} ballots of {totals["registered"]:,} registered voters).</p>
<p>The first-round leader lost in {len(reversed_leads)} of the {len(rows)} runoffs: {reversal_names}.</p>
<h3>Same two regions, four cycles</h3>
<p>Lima Provincias and Pasco held runoffs in all four cycles. Pooled turnout was {values}. It fell {change:.2f} percentage points from 2010 to 2022 even as {additional:,} more ballots were cast.</p>
<div class="ct-table-wrap ct-table" role="region" aria-label="2010 regional runoff results" tabindex="0"><table>
<caption>Elected presidents, opposing organizations, vote margins and turnout</caption>
<thead><tr><th scope="col">Constituency</th><th scope="col">Elected</th><th scope="col">Runner-up organization</th>
<th scope="col">Valid votes and margin</th><th scope="col">Turnout</th></tr></thead>
<tbody>{''.join(map(row, rows))}</tbody></table></div>
<p>{escape(data["methodology"])}</p>
<p><a href="{sources["results"]}">ONPE official counts</a> · <a href="{sources["register"]}">ONPE electoral register</a> ·
<a href="{sources["jne_closeout"]}">JNE election record</a> ·
<a href="{route}-2010.csv" download>Download 2010 CSV</a> · <a href="{route}-2010.json">View 2010 JSON</a></p></section>'''
