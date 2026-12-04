"""Render official state executive results, separate from national votes by state."""
import csv
from html import escape
import json
from pathlib import Path

DATA = Path(__file__).with_name('governors-bra-2022.json')
ROUTE = '/countries/bra/governors'
FIELDS = ('country', 'state_code', 'state', 'office', 'year', 'round', 'date', 'eligible',
          'cast', 'valid', 'blank', 'null', 'annulled', 'annulled_under_review', 'candidate_number',
          'candidate', 'party', 'candidate_valid_votes', 'official_status')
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


def state_section(state):
    rounds = []
    name = escape(state['name'])
    for race in state['rounds']:
        title = 'First round · Oct 2' if race['round'] == 1 else 'Runoff · Oct 30'
        numbers = ' · '.join(f'{race[k]:,} {label}' for k, label in
                            [('valid','valid'),('blank','blank'),('null','null'),
                             ('annulled','annulled'),('annulledUnderReview','annulled under review')] if k in ('valid','blank','null') or race[k])
        rounds.append(f'<section><h3>{title}</h3><p>{pct(race["cast"],race["eligible"])} turnout · '
                      f'{race["cast"]:,} ballots cast / {race["eligible"]:,} eligible<br>{numbers}</p>'
                      + result_table(race) + '</section>')
    chosen = state['rounds'][-1]
    winner = chosen['candidates'][0]
    outcome = 'runoff' if len(state['rounds']) == 2 else 'first round'
    return (f'<details id="state-{escape(state["code"])}" class="gov-state" name="state-results">'
            f'<summary><strong>{name}</strong><span>{escape(winner["name"])} · {escape(winner["party"])} · {outcome}'
            '</span></summary>' + ''.join(rounds) + '</details>')


def rows(data):
    for state in data['states']:
        for race in state['rounds']:
            day = data['firstRoundDate'] if race['round'] == 1 else data['runoffDate']
            for c in race['candidates']:
                yield ['BRA',state['code'],state['name'],'governor',2022,race['round'],day,
                       *[race[k] for k in ('eligible','cast','valid','blank','null','annulled','annulledUnderReview')],
                       *[c[k] for k in ('number','name','party','votes','result')]]


def build_governors(target, shell, country_views, assets):
    data = json.loads(DATA.read_text())
    page = target / 'countries/bra'
    page.mkdir(parents=True, exist_ok=True)
    with (page / 'governors.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(FIELDS)
        writer.writerows(rows(data))
    (page / 'governors.json').write_text(DATA.read_text(), encoding='utf-8')
    links = ''.join(f'<a href="{escape(s["url"], quote=True)}">{k}</a> ' for k, s in
                    [('Candidate results (ZIP)', data['sources']['candidate']), ('Ballot totals (ZIP)', data['sources']['totals'])])
    body = f'''<div class="ct-page"><header class="ct-hero"><p class="eyebrow">Brazil · State elections</p>
<h1>Governor elections, 2022</h1><p class="sub">Results for Brazil’s 26 states and the Federal District. These are elections for governor, not presidential votes by state.</p>
{country_views('BRA', 'Brazil', 'governors')}</header>
<section class="ct-section" aria-labelledby="gov-results"><h2 id="gov-results">Results by state</h2>
<p>15 contests decided in the first round and 12 by runoff. Select a state for candidate results and turnout.</p>
<p><a href="{ROUTE}.csv" download>Download results CSV</a> · <a href="{ROUTE}.json">View data and provenance JSON</a></p>
{''.join(map(state_section, data['states']))}</section>
<section class="ct-section" aria-labelledby="gov-method"><h2 id="gov-method">Sources and ballot totals</h2>
<p><a href="{escape(data['sourcePage'], quote=True)}">Superior Electoral Court (TSE) · Open election data</a><br>{links}</p>
<p>Candidate share uses valid votes. Turnout uses all ballots cast divided by eligible voters. Blank and null ballots are shown separately. The null total includes technical null ballots. TSE reports annulled ballots and ballots annulled under judicial review separately; neither is added to valid votes.</p>
<p>This view covers the regular 2022 cycle only. It excludes later special elections. Earlier cycles and state assemblies are not yet included here.</p></section></div>'''
    (page / 'governors.html').write_text(shell('Brazil governor elections, 2022', 'State governor election results for all 27 Brazilian federal units.', ROUTE, body, assets + '<link rel="stylesheet" href="/governors-v1.css">'), encoding='utf-8')
