"""Compare certified-cycle turnout and the later runoff registration roll."""
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).with_name('peru-runoff-turnout.json')
METHOD = 'Turnout is ballots cast, including blank and null votes, divided by registered voters. Group rates divide group totals, not the average of regional percentages. Null means no runoff in that cycle. The 2026 column shows registration, not ballots cast or turnout.'
FIELDS = ('constituency_code', 'constituency', 'registered_2022', 'ballots_cast_2022',
          'turnout_pct_2022', 'registered_2026', 'source_2022', 'source_2026')


def turnout_pct(cast, registered):
    return round(100 * cast / registered, 2)


def turnout_payload(constituencies):
    data = json.loads(DATA.read_text(encoding='utf-8'))
    historic = data['historical_registered_and_ballots_cast']
    current = data['registered_2026']
    names = {code: name for code, name, _ in constituencies}
    if set(current) != {code for code, _, parties in constituencies if parties} or not set(historic) <= names.keys():
        raise ValueError('Turnout fixture and runoff rosters disagree.')
    rows = []
    for code, name, _ in constituencies:
        if code not in historic and code not in current:
            continue
        registered, cast = historic.get(code, (None, None))
        if registered is not None and not 0 < cast <= registered:
            raise ValueError(f'Invalid turnout for {code}')
        rows.append(dict(constituency_code=code, constituency=name, registered_2022=registered,
                         ballots_cast_2022=cast, turnout_pct_2022=turnout_pct(cast, registered) if registered else None,
                         registered_2026=current.get(code), source_2022=data['source_2022'] if registered else None,
                         source_2026=data['source_2026'] if code in current else None))
    keys = sorted(historic.keys() & current.keys())

    def totals(old_codes, new_codes):
        registered = sum(historic[c][0] for c in old_codes)
        ballots = sum(historic[c][1] for c in old_codes)
        return dict(constituencies_2022=len(old_codes), registered_2022=registered, ballots_cast_2022=ballots,
                    turnout_pct_2022=turnout_pct(ballots, registered), constituencies_2026=len(new_codes),
                    registered_2026=sum(current[c] for c in new_codes))

    return dict(election_date_2022=data['election_date_2022'], election_date_2026=data['election_date_2026'],
                source_2022=data['source_2022'], source_2026=data['source_2026'], methodology=METHOD,
                all_runoffs=totals(historic, current), matched_runoffs=totals(keys, keys),
                matched_constituency_codes=keys, constituencies=rows)


def render_turnout(archive, constituencies, route):
    data = turnout_payload(constituencies)
    out = archive.with_name(archive.name + '-turnout')
    out.with_suffix('.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with out.with_suffix('.csv').open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(data['constituencies'])
    full, matched = data['all_runoffs'], data['matched_runoffs']

    def count(value):
        return f'{value:,}' if value is not None else '<span aria-label="No runoff">—</span>'

    def percent(value):
        return f'{value:.2f}%' if value is not None else '<span aria-label="No runoff">—</span>'

    rows = ''.join(f'<tr><th scope="row">{escape(row["constituency"])}</th>'
                   f'<td>{count(row["registered_2022"])}</td><td>{count(row["ballots_cast_2022"])}</td>'
                   f'<td>{percent(row["turnout_pct_2022"])}</td><td>{count(row["registered_2026"])}</td></tr>'
                   for row in data['constituencies'])
    return f'''<section class="ct-section" aria-labelledby="runoff-turnout">
<h2 id="runoff-turnout">Runoff turnout and voter registration</h2>
<p>In 2022, {full["ballots_cast_2022"]:,} of {full["registered_2022"]:,} registered voters cast ballots across nine runoff constituencies ({full["turnout_pct_2022"]:.2f}%). The 15 runoffs in 2026 had {full["registered_2026"]:,} registered voters. That’s the number eligible to vote, not the number who voted.</p>
<p>In the seven constituencies with runoffs in both years, 2022 turnout was {matched["turnout_pct_2022"]:.2f}% ({matched["ballots_cast_2022"]:,} of {matched["registered_2022"]:,}). The same seven had {matched["registered_2026"]:,} registered voters in 2026.</p>
<div class="ct-table-wrap ct-table" role="region" aria-label="Peru runoff turnout and registration" tabindex="0"><table>
<caption>2022 turnout and 2026 voter registration. A dash means no runoff in that year.</caption>
<thead><tr><th scope="col">Constituency</th><th scope="col">Registered 2022</th><th scope="col">Cast 2022</th>
<th scope="col">Turnout 2022</th><th scope="col">Registered 2026</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>Turnout includes blank and null ballots. The seven-region rate uses the combined ballots and register, not an average of seven percentages.</p>
<p><a href="{escape(data["source_2022"], quote=True)}">ONPE 2022 turnout report (Table 16)</a> ·
<a href="{escape(data["source_2026"], quote=True)}">Reniec 2026 voter register</a> ·
<a href="{route}-turnout.csv" download>Download turnout and registration CSV</a> ·
<a href="{route}-turnout.json">View turnout and registration JSON</a></p></section>'''
