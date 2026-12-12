"""Render official state executive results, separate from national votes by state."""
import csv
from html import escape
import json
from pathlib import Path
from datetime import date

DATA = {year: Path(__file__).with_name(f'governors-bra-{year}.json') for year in (2018, 2022, 2026)}
ROUTE = '/countries/bra/governors'
FIELDS = ('country', 'state_code', 'state', 'office', 'year', 'round', 'date', 'eligible',
          'cast', 'valid', 'blank', 'null', 'annulled', 'annulled_under_review', 'candidate_number',
          'candidate', 'party', 'candidate_valid_votes', 'official_status')
EXTRA_2026 = ('candidate_id', 'technical_null_included', 'source_url', 'source_sha256')
STATUS = {'ELEITO': 'Elected', '2º TURNO': 'Advanced to runoff', 'NÃO ELEITO': 'Not elected'}


def pct(x, y):
    return f'{100*x/y:.2f}%' if y else 'Not available'


def result_table(race):
    table_rows = []
    for c in race['candidates']:
        result = STATUS.get(c['result'], c['result'])
        assert isinstance(result, str) and result
        table_rows.append(
            f'<tr><th scope="row">{escape(c["name"])}</th><td>{escape(c["party"])}</td>'
            f'<td>{c["votes"]:,}</td><td>{pct(c["votes"], race["valid"])}</td><td>{escape(result)}</td></tr>')
    return ('<div class="ct-table" role="region" aria-label="Candidate vote table" tabindex="0"><table>'
            '<caption>Votes counted as valid by TSE</caption><thead><tr>'
            '<th scope="col">Candidate</th><th scope="col">Party</th><th scope="col">Votes</th>'
            '<th scope="col">Valid share</th><th scope="col">Result</th></tr></thead><tbody>'
            + ''.join(table_rows) + '</tbody></table></div>')


def state_section(state, data, comparison):
    rounds = []
    name = escape(state['name'])
    for race in state['rounds']:
        first = race['round'] == 1
        day = date.fromisoformat(data['firstRoundDate' if first else 'runoffDate'])
        title = ('First round' if first else 'Runoff') + f' · {day:%b} {day.day}'
        numbers = ' · '.join(f'{race[k]:,} {label}' for k, label in
                            [('valid','valid'),('blank','blank'),('null','null'),
                             ('annulled','annulled'),('annulledUnderReview','annulled under review'),
                             ('annulledSeparatelyTallied','annulled, tallied separately')] if k in ('valid','blank','null') or race.get(k))
        provenance = ''
        if data['year'] == 2026:
            provenance = f'<p><a href="{escape(race["source"], quote=True)}">Official TSE result</a></p>'
        rounds.append(f'<section><h3>{title}</h3><p>{pct(race["cast"],race["eligible"])} turnout · '
                      f'{race["cast"]:,} ballots cast / {race["eligible"]:,} eligible<br>{numbers}</p>'
                      + result_table(race) + provenance + '</section>')
    chosen = state['rounds'][-1]
    winner = chosen['candidates'][0]
    outcome = 'runoff' if len(state['rounds']) == 2 else 'first round'
    other = comparison[state['code']]['rounds'][-1]
    other_winner = other['candidates'][0]
    other_year = 2018 if data['year'] == 2022 else 2022
    other_route = cycle_route(other_year)
    other_share = pct(other_winner['votes'], other['valid'])
    other_info = (f'<section><p><a href="{other_route}#state-{state["code"]}">'
                  f'{other_year} result for {name}</a>: {escape(other_winner["name"])} '
                  f'({escape(other_winner["party"])}), {other_share} of valid votes in the '
                  f'{"first round" if other["round"] == 1 else "runoff"}.</p></section>')
    return (f'<details id="state-{escape(state["code"])}" class="gov-state" name="state-results">'
            f'<summary><strong>{name}</strong><span>{escape(winner["name"])} · {escape(winner["party"])} · {outcome}'
            '</span></summary>' + ''.join(rounds) + other_info + '</details>')


def rows(data):
    for state in data['states']:
        for race in state['rounds']:
            day = data['firstRoundDate'] if race['round'] == 1 else data['runoffDate']
            for c in race['candidates']:
                yield ['BRA',state['code'],state['name'],'governor',data['year'],race['round'],day,
                       *[race[k] for k in ('eligible','cast','valid','blank','null','annulled','annulledUnderReview')],
                       *[c[k] for k in ('number','name','party','votes','result')],
                       *([race.get('annulledSeparatelyTallied', 0)] if data['year'] == 2018 else []),
                       *([c['candidate_id'], race['technicalNullIncluded'], race['source'], race['sha256']]
                         if data['year'] == 2026 else [])]


def cycle_route(year):
    return ROUTE if year == 2022 else f'{ROUTE}-{year}'


def build_governors(target, shell, country_views, assets):
    cycles = {year: json.loads(path.read_text()) for year, path in DATA.items()}
    for year, data in cycles.items():
        other = cycles[2018 if year == 2022 else 2022]
        comparisons = {state['code']: state for state in other['states']}
        build_cycle(target, shell, country_views, assets, data, comparisons)


def build_cycle(target, shell, country_views, assets, data, comparisons):
    year = data['year']
    route = cycle_route(year)
    archive = target / route.lstrip('/')
    runoffs = sum(len(state['rounds']) == 2 for state in data['states'])
    cycle_links = ' · '.join(
        f'<strong aria-current="page">{y}</strong>' if y == year else f'<a href="{cycle_route(y)}">{y}</a>'
        for y in DATA)

    page = target / 'countries/bra'
    page.mkdir(parents=True, exist_ok=True)
    with archive.with_suffix('.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS + (('annulled_separately_tallied',) if year == 2018 else EXTRA_2026 if year == 2026 else ()))
        writer.writerows(rows(data))
    archive.with_suffix('.json').write_text(DATA[year].read_text(), encoding='utf-8')
    links = '' if year == 2026 else ''.join(f'<a href="{escape(s["url"], quote=True)}">{k}</a> ' for k, s in
                    [('Candidate results (ZIP)', data['sources']['candidate']), ('Ballot totals (ZIP)', data['sources']['totals'])])
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Brazil · State elections</p>
<h1>Governor elections, {year}</h1><p class="sub">Results for Brazil’s 26 states and the Federal District. These are elections for governor, not presidential votes by state.</p>
{country_views('BRA', 'Brazil', 'governors')}<nav aria-label="Governor election year">{cycle_links}</nav></header>
<section class="ct-section" aria-labelledby="gov-results"><h2 id="gov-results">Results by state</h2>
<p>{27-runoffs} contests decided in the first round and {runoffs} by runoff. Select a state for candidate results and turnout.</p>
<p><a href="{route}.csv" download>Download results CSV</a> · <a href="{route}.json">View data and provenance JSON</a></p>
{''.join(state_section(state, data, comparisons) for state in data['states'])}</section>
<section class="ct-section" aria-labelledby="gov-method"><h2 id="gov-method">Sources and ballot totals</h2>
<p><a href="{escape(data['sourcePage'], quote=True)}">Superior Electoral Court (TSE) · Open election data</a><br>{links}</p>
<p>Candidate share uses valid votes. Turnout uses all ballots cast divided by eligible voters. Blank and null ballots are shown separately. The null total includes technical null ballots. TSE distinguishes annulled ballots, ballots annulled under judicial review, and annulled ballots it tallied separately. None are added to valid votes.</p>
<p>This view covers the regular {year} cycle. It excludes special elections. Winning shares in a first round and a runoff are not directly comparable. The archive covers governor races only; state assemblies are not yet included.</p></section></div>'''
    archive.with_suffix('.html').write_text(shell(f'Brazil governor elections, {year}', 'State governor election results for all 27 Brazilian federal units.', route, body, assets + '<link rel="stylesheet" href="/governors-v1.css">'), encoding='utf-8')
