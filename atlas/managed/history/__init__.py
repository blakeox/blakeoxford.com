"""Render a static, source-backed electoral history track."""
from datetime import date
from html import escape
import json
from pathlib import Path

CATEGORIES = {
    'legislative': 'Legislative vote',
    'municipal': 'Municipal vote',
    'restricted_consultation': 'Restricted consultation',
    'restricted_plebiscite': 'Disputed constitutional vote',
    'plebiscite': 'Plebiscite',
    'referendum': 'Referendum',
    'congress': 'Chosen by Congress',
    'college': 'Electoral college',
    'direct': 'Direct presidential vote',
    'runoff': 'Presidential runoff',
    'restricted': 'Restricted presidential vote',
    'military': 'Institutional interruption',
    'restricted_period': 'Restricted competition',
    'no_vote': 'Vote not held',
    'gap': 'Historical coverage break',
    'milestone': 'Context milestone',
}
ERAS = [
    ('foundations', 'Foundations', '1821–1910', '1821', '1912'),
    ('franchise', 'Voting expands', '1912–1928', '1912', '1930'),
    ('interruptions', 'Coups, elections and restrictions', '1930–1983', '1930', '1983'),
    ('democracy', 'Return to democracy', '1983–today', '1983', '9999'),
]
BREAKS = {'military', 'restricted_period', 'no_vote', 'gap'}
BALLOTS = {'college', 'direct', 'runoff', 'restricted'}
CHILE_ERAS = [
    ('early-republic', 'Early elections', '1810–1924', '1810', '1925'),
    ('franchise', 'Direct elections and voting rights', '1925–1973', '1925', '1973-09-11'),
    ('military-rule', 'Military rule and transition', '1973–1990', '1973-09-11', '1991'),
]
HERE = Path(__file__).resolve().parent

def safe_date(value):
    if len(value) == 4 and value.isascii() and value.isdecimal():
        return int(value)
    parsed = date.fromisoformat(value)
    assert parsed.isoformat() == value
    return parsed.year

def validate(data, country):
    events, sources = data['events'], data['sources']
    assert data['country'] == country and len(events) == len({e['date'] for e in events})
    assert all(len(s) == 2 and s[1].startswith('https://') for s in sources.values())
    assert [e['date'] for e in events] == sorted(e['date'] for e in events)
    if country == 'Argentina':
        assert {e['date'] for e in events if e['kind'] == 'military'} == {
            '1930-09-06', '1943-06-04', '1955-09-16', '1962-03-29', '1966-06-28', '1976-03-24'
        }
    for e in events:
        safe_date(e['date'])
        assert e['kind'] in CATEGORIES and e['source'] and all(key in sources for key in e['source'])
        if 'end' in e:
            safe_date(e['end'])
            assert e['end'] > e['date'] and e['kind'] in BREAKS
        assert all(len(f) == 2 for f in e.get('figures', []))
        assert not e.get('figures') or e['kind'] in BALLOTS

def display_date(value):
    if len(value) == 4:
        return value
    return date.fromisoformat(value).strftime('%d %b %Y').lstrip('0')

def render_event(event, sources):
    key, start, kind = event['date'], event['date'], event['kind']
    when = f'<time datetime="{start}">{display_date(start)}</time>'
    if 'end' in event:
        stop = event['end']
        when += f' to <time datetime="{stop}">{display_date(stop)}</time>'
    links = ''.join(f'<li><a href="{escape(sources[i][1], quote=True)}">{escape(sources[i][0])}</a></li>' for i in event['source'])
    items = ''.join(f'<div><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>' for label, value in event.get('figures', []))
    figures = f'<dl class="hist-figures">{items}</dl>' if items else ''
    party = f'<span class="hist-party">{escape(event["party"])}</span>' if 'party' in event else ''
    modifier = ' hist-break' if kind in BREAKS else ''
    return (
        f'<li class="hist-event panel{modifier}" id="hist-{key}"><p class="hist-date">{when}</p>'
        f'<div><p class="hist-kind">{CATEGORIES[kind]} {party}</p><h3>{escape(event["title"])}</h3>'
        f'<p>{escape(event["notes"])}</p>{figures}<details><summary>Sources</summary><ul>{links}</ul></details></div></li>'
    )

def render_eras(data, eras):
    sources, rows = data['sources'], data['events']
    nav, sections = [], []
    for key, name, years, a, b in eras:
        nav.append(f'<a href="#{key}">{name} <small>{years}</small></a>')
        members = ''.join(render_event(x, sources) for x in rows if a <= x['date'] < b)
        sections.append(f'<section id="{key}" class="hist-era" aria-labelledby="{key}-heading">'
                        f'<p class="eyebrow">{years}</p><h2 id="{key}-heading">{name}</h2><ol>{members}</ol></section>')
    return ''.join(nav), ''.join(sections)


def build_history(target, page_shell):
    data = json.loads((HERE / 'argentina.json').read_text())
    validate(data, 'Argentina')
    nav, sections = render_eras(data, ERAS)
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/countries">Countries</a>
<a href="/countries/arg">Argentina</a><span aria-current="page">Election history</span></nav>
<header><p class="eyebrow">Argentina · Electoral history</p><h1>From Congress to the ballot box</h1>
<p class="sub">Start with the early presidency in 1826, trace the electoral college from 1854, and see when voting expanded, was restricted, or did not take place.</p></header>
<nav class="hist-nav" aria-label="Historical eras">{nav}</nav>
<section class="hist-method panel" aria-labelledby="history-method"><h2 id="history-method">Read the timeline</h2>
<p>Congressional selection, electoral-college votes, and popular ballots are different measures. A shaded period identifies an institutional break or restricted competition, not zero votes. Elections during transitions appear as separate entries.</p>
<p>Year-only entries do not imply an exact date. Where verified counts aren’t shown, the entry is historical context, not a numeric result. The timeline covers presidential elections and selected related events, not every legislative or provincial vote.</p>
<p><a href="/compare">Compare 2019 and 2023 by district</a> · <a href="/elections">Browse recent elections</a> · <a href="/argentina-history.json">Download timeline data</a></p></section>
{sections}'''
    (target / 'argentina-history.html').write_text(page_shell(
        'Argentina election history · Election Atlas',
        'Argentina’s presidential history from 1826: elections, voting reforms, democratic interruptions and results.',
        '/argentina-history', body, '<link rel="stylesheet" href="/history-v1.css">'))
    (target / 'argentina-history.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')


def validate_chile(data):
    validate(data, 'Chile')
    rows = {e['date']: e for e in data['events']}
    transitions = {
        '1811-05-06': 'legislative', '1826-07-08': 'congress',
        '1930-03-02': 'no_vote', '1970-09-04': 'direct', '1970-10-24': 'congress',
        '1973-09-11': 'military', '1978-01-04': 'restricted_consultation',
        '1980-09-11': 'restricted_plebiscite', '1988-10-05': 'plebiscite',
        '1989-12-14': 'direct', '1990-03-11': 'milestone',
    }
    assert all(rows[day]['kind'] == kind for day, kind in transitions.items())
    assert rows['1973-09-11']['end'] == '1990-03-11'
    result = data['plebiscite_1988']
    national, regions = result['national'], result['regions']
    assert result['date'] == '1988-10-05' and result['source'] in rows[result['date']]['source']
    assert len(regions) == len({r['code'] for r in regions}) == 13
    assert [r['code'] for r in regions if r['yes'] > r['no']] == ['IX', 'X']
    assert next(r['no'] - r['yes'] for r in regions if r['code'] == 'XI') == 7
    assert (national['yes'], national['no'], national['invalid'], national['blank'], national['registered']) == (
        3_119_110, 3_967_579, 94_594, 70_660, 7_429_404
    )
    for row in [national, *regions]:
        assert row['yes'] + row['no'] == row['valid']
        assert row['valid'] + row['invalid'] + row['blank'] == row['ballots'] <= row['registered']
        assert abs(row['no_share_of_valid'] - 100 * row['no'] / row['valid']) < 1e-7
        assert abs(row['no_share_of_ballots'] - 100 * row['no'] / row['ballots']) < 1e-7
    for field in ('yes', 'no', 'invalid', 'blank', 'valid', 'ballots', 'registered'):
        assert sum(row[field] for row in regions) == national[field], field


    first, transition = data['presidential_1925'], data['presidential_1989']
    assert all(r['source'] in rows[r['date']]['source'] for r in (first, transition))
    provinces, totals = first['provinces'], first['national']
    assert len(provinces) == len({r['province'] for r in provinces}) == 22
    assert sum(r['figueroa'] for r in provinces) == totals['figueroa'] == 185_987
    assert sum(r['salas'] for r in provinces) == totals['salas'] == 74_091
    assert totals['figueroa'] + totals['salas'] + totals['dispersos'] == totals['cast'] == 260_695
    assert totals['registered'] == 302_304
    national89 = transition['national']
    assert [c['votes'] for c in national89['candidates']] == [3_850_571, 2_052_116, 1_077_172]
    assert sum(c['votes'] for c in national89['candidates']) == national89['valid'] == 6_979_859


def chile_first_direct(result, sources):
    national = result['national']
    source = escape(sources[result['source']][1], quote=True)
    rows = ''.join(
        f'<tr><th scope="row">{escape(r["province"])}</th><td>{r["figueroa"]:,}</td><td>{r["salas"]:,}</td></tr>'
        for r in result['provinces']
    )
    return f'''<section class="hist-method hist-breakdown panel" id="presidential-1925" aria-labelledby="presidential-1925-heading">
<p class="eyebrow">24 October 1925 · First direct presidential election</p>
<h2 id="presidential-1925-heading">The first direct presidential vote, province by province</h2>
<p>Figueroa received 185,987 votes. The original ruling and the sum of the 22 province rows agree, despite a higher total sometimes cited later.</p>
<p>The tribunal recorded {national['cast']:,} ballots and {national['registered']:,} registered voters. Its separate <i>dispersos</i> category includes {national['dispersos']:,} ballots for other names, blank or invalid ballots. The table shows only the two named candidates and does not imply provincial turnout. <a href="{source}">Read the original scrutiny (PDF)</a>.</p>
<div class="hist-table-scroll" tabindex="0" role="region" aria-label="Scrollable 1925 province vote table">
<table><caption>Candidate votes across 22 historical provinces</caption><thead><tr>
<th scope="col">1925 province</th><th scope="col">Emiliano Figueroa</th><th scope="col">José Santos Salas</th>
</tr></thead><tbody>{rows}</tbody></table></div></section>'''


def chile_breakdown(result, sources):
    totals, regions = result['national'], result['regions']
    source = escape(sources[result['source']][1], quote=True)
    rows = []
    for r in regions:
        no_won = r['no'] > r['yes']
        rows.append(
            f'<tr><th scope="row">{escape(r["code"])} · {escape(r["label"])}</th>'
            f'<td>{r["no"]:,}</td><td>{r["yes"]:,}</td>'
            f'<td>{r["no_share_of_valid"]:.2f}%</td>'
            f'<td>{"No" if no_won else "Sí"} by {abs(r["no"] - r["yes"]):,}</td></tr>'
        )
    return f'''<section class="hist-method hist-breakdown panel" id="plebiscite-results" aria-labelledby="plebiscite-heading">
<p class="eyebrow">5 October 1988 · Transition plebiscite</p>
<h2 id="plebiscite-heading">How Chile voted on continued rule by Pinochet</h2>
<dl class="hist-figures"><div><dt>No votes</dt><dd>{totals['no']:,}</dd></div>
<div><dt>Sí votes</dt><dd>{totals['yes']:,}</dd></div>
<div><dt>No share of valid options</dt><dd>{totals['no_share_of_valid']:.2f}%</dd></div>
<div><dt>No share of all ballots</dt><dd>{totals['no_share_of_ballots']:.2f}%</dd></div></dl>
<p>No led in 11 of the 13 regions then in use. Sí led in La Araucanía and Los Lagos; No led by just seven votes in Aysén.</p>
<p>Valid options exclude {totals['invalid']:,} invalid and {totals['blank']:,} blank ballots. These are 1988 reporting regions, not today’s boundaries. <a href="{source}">Read the electoral tribunal’s definitive ruling (PDF)</a>.</p>
<div class="hist-table-scroll" tabindex="0" role="region" aria-label="Scrollable regional vote table">
<table><caption>Definitive regional results in 1988 reporting order</caption><thead><tr>
<th scope="col">1988 region</th><th scope="col">No votes</th><th scope="col">Sí votes</th>
<th scope="col">No share of valid options</th><th scope="col">Regional lead</th>
</tr></thead><tbody>{"".join(rows)}</tbody></table></div></section>'''


def build_chile_history(target, page_shell):
    data = json.loads((HERE / 'chile.json').read_text(encoding='utf-8'))
    validate_chile(data)

    nav, sections = render_eras(data, CHILE_ERAS)
    first = chile_first_direct(data['presidential_1925'], data['sources'])
    breakdown = chile_breakdown(data['plebiscite_1988'], data['sources'])
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/countries">Countries</a>
<a href="/countries/chl">Chile</a><span aria-current="page">Election history</span></nav>
<header><p class="eyebrow">Chile · Electoral history</p><h1>From the first Congress to the return of democracy</h1>
<p class="sub">Follow Chile’s early parliamentary contests, the spread of voting rights, and the transition from military rule.</p></header>
<nav class="hist-nav" aria-label="Historical eras">{nav}<a href="#presidential-1925">1925 province results</a><a href="#plebiscite-results">1988 regional results</a></nav>
<section class="hist-method panel" aria-labelledby="history-method"><h2 id="history-method">Read the timeline</h2>
<p>Congressional selections, restricted consultations, and popular elections are separate events. The shaded military-rule period marks a break in regular national elections. It does not mean no ballots took place during those years.</p>
<p>This is a selected chronology, not a complete list of every election. Figures from differing voting rules or eras are not a continuous vote-share series.</p>
<p><a href="/countries/chl">Recent Chilean results and trends</a> · <a href="/argentina-history">Argentina’s historical timeline</a> · <a href="/chile-history.json">Download timeline and regional results</a></p></section>
{sections}{first}{breakdown}'''
    (target / 'chile-history.html').write_text(page_shell(
        'Chile election history · Election Atlas',
        'Chile’s electoral history from 1810 to 1990, with definitive 1988 plebiscite results by historical region.',
        '/chile-history', body, '<link rel="stylesheet" href="/history-v1.css">'), encoding='utf-8')
    (target / 'chile-history.json').write_text(
        json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')


def build_brazil_history(target, page_shell):
    data = json.loads((HERE / 'brazil.json').read_text(encoding='utf-8'))
    validate(data, 'Brazil')
    by_date = {event['date']: event for event in data['events']}
    assert by_date['1937-11-10']['kind'] == 'no_vote'
    assert by_date['1964-04-01']['end'] == '1985-03-15'
    assert by_date['1985-01-15']['kind'] == 'college'
    assert by_date['1989-12-17']['kind'] == 'runoff'
    nav, sections = render_eras(data, [
        ('empire-and-republic', 'Cortes, empire and republic', '1821–1930', '1821', '1930-10-24'),
        ('vargas-and-democracy', 'Franchise, Estado Novo and return to voting', '1930–1963', '1930-10-24', '1964-04-01'),
        ('military-and-transition', 'Military rule and the return to direct voting', '1964–1993', '1964-04-01', '1994'),
    ])
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/timelines">All timelines</a>
<a href="/timelines/bra">Brazil timeline</a><span aria-current="page">Extended history</span></nav>
<header><p class="eyebrow">Brazil · Electoral history</p><h1>From the Portuguese Cortes to direct presidential voting</h1>
<p class="sub">Follow major changes in who could vote, what offices were on the ballot, and how Brazil returned to direct presidential elections.</p></header>
<nav class="hist-nav" aria-label="Historical eras">{nav}</nav>
<section class="hist-method panel"><h2>Read the timeline</h2>
<p>The Estado Novo marked a suspension of political elections. During military rule after 1964, direct presidential voting stopped, while other ballots continued under restrictions. The 1985 indirect selection, the civilian handover, and the 1989 popular vote are separate events.</p>
<p>This chronology is selective. <a href="/timelines/bra">Open Brazil’s archive timeline</a> · <a href="/brazil-history.json">Download historical data</a></p></section>
{sections}'''
    (target / 'brazil-history.html').write_text(page_shell(
        'Brazil election history · Election Atlas',
        'Brazil’s electoral history from the 1821 Cortes to the 1993 plebiscite.',
        '/brazil-history', body, '<link rel="stylesheet" href="/history-v1.css">'), encoding='utf-8')
    (target / 'brazil-history.json').write_text(
        json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
