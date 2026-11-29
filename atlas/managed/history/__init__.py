"""Render a static, source-backed electoral history track."""
from datetime import date
from html import escape
import json
from pathlib import Path

CATEGORIES = {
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
    ('foundations', 'Foundations', '1821–1910', 1821, 1912),
    ('franchise', 'Voting expands', '1912–1928', 1912, 1930),
    ('interruptions', 'Coups, elections and restrictions', '1930–1983', 1930, 1983),
    ('democracy', 'Return to democracy', '1983–today', 1983, 9999),
]
BREAKS = {'military', 'restricted_period', 'no_vote', 'gap'}
BALLOTS = {'college', 'direct', 'runoff', 'restricted'}
HERE = Path(__file__).resolve().parent

def safe_date(value):
    if len(value) == 4 and value.isascii() and value.isdecimal():
        return int(value)
    parsed = date.fromisoformat(value)
    assert parsed.isoformat() == value
    return parsed.year

def validate(data):
    events, sources = data['events'], data['sources']
    assert data['country'] == 'Argentina' and len(events) == len({e['date'] for e in events})
    assert all(len(s) == 2 and s[1].startswith('https://') for s in sources.values())
    assert [e['date'] for e in events] == sorted(e['date'] for e in events)
    assert set(e['date'] for e in events if e['kind'] == 'military') == {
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

def build_history(target, page_shell):
    data = json.loads((HERE / 'argentina.json').read_text())
    validate(data)
    sources, rows = data['sources'], data['events']
    nav, sections = [], []
    for key, name, years, a, b in ERAS:
        approximate = (lambda x: a <= safe_date(x['date']) < b)
        nav.append(f'<a href="#{key}">{name} <small>{years}</small></a>')
        members = ''.join(render_event(x, sources) for x in rows if approximate(x))
        sections.append(f'<section id="{key}" class="hist-era" aria-labelledby="{key}-heading">'
                        f'<p class="eyebrow">{years}</p><h2 id="{key}-heading">{name}</h2><ol>{members}</ol></section>')
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/countries">Countries</a>
<a href="/countries/arg">Argentina</a><span aria-current="page">Election history</span></nav>
<header><p class="eyebrow">Argentina · Electoral history</p><h1>From Congress to the ballot box</h1>
<p class="sub">Start with the early presidency in 1826, trace the electoral college from 1854, and see when voting expanded, was restricted, or did not take place.</p></header>
<nav class="hist-nav" aria-label="Historical eras">{"".join(nav)}</nav>
<section class="hist-method panel" aria-labelledby="history-method"><h2 id="history-method">Read the timeline</h2>
<p>Congressional selection, electoral-college votes, and popular ballots are different measures. A shaded period identifies an institutional break or restricted competition, not zero votes. Elections during transitions appear as separate entries.</p>
<p>Year-only entries do not imply an exact date. Where verified counts aren’t shown, the entry is historical context, not a numeric result. The timeline covers presidential elections and selected related events, not every legislative or provincial vote.</p>
<p><a href="/compare">Compare 2019 and 2023 by district</a> · <a href="/elections">Browse recent elections</a> · <a href="/argentina-history.json">Download timeline data</a></p></section>
{"".join(sections)}'''
    (target / 'argentina-history.html').write_text(page_shell(
        'Argentina election history · Election Atlas',
        'Argentina’s presidential history from 1826: elections, voting reforms, democratic interruptions and results.',
        '/argentina-history', body, '<link rel="stylesheet" href="/history-v1.css">'))
    (target / 'argentina-history.json').write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
