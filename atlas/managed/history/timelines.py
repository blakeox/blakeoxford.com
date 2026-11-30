"""Comparable country timelines built from the same archives as country profiles."""
from calendar import month_abbr
from datetime import date
from html import escape
import json
from pathlib import Path

from countries import REGION, SOURCES, href_map, pres_key, valid_url

CSS = '<link rel="stylesheet" href="/history-v1.css">'
FILTER_ASSET = '<script type="module" src="/timeline-filter-v1.js"></script>'
HISTORY = {
    'ARG': ('1821–2023', '/argentina-history', 'From congressional selection and early elections through democratic interruptions and restoration.'),
    'CHL': ('1810–1990', '/chile-history', 'From the first congressional elections through military rule and the 1988 transition plebiscite.'),
}
CUBA = [
    {'date': '2023-03-26', 'type': 'assembly_ballot', 'title': 'National Assembly vote',
     'note': 'All 470 candidates were elected to 470 seats; reported turnout was 75.9%. These are not multiparty vote shares.',
     'source': 'IPU Parline', 'url': 'https://data.ipu.org/parliament/CU/CU-LC01/election/CU-LC01-E20230326/'},
    {'date': '2023-04-19', 'type': 'indirect', 'title': 'Assembly re-elects Miguel Díaz-Canel',
     'note': 'The National Assembly voted for the president. This was not a direct presidential ballot.',
     'source': 'Associated Press report on the Assembly vote',
     'url': 'https://www.pbs.org/newshour/world/cubas-parliament-ratifies-president-diaz-canel-for-new-5-year-term'},
]
LABELS = {'presidential': 'Presidential vote', 'runoff': 'Presidential runoff',
          'legislative': 'Lower-house vote', 'assembly_ballot': 'National Assembly ballot',
          'indirect': 'Chosen by Assembly'}


EVENT_GROUPS = {
    'presidential': ('Presidential', {'presidential', 'runoff', 'indirect'}),
    'congressional': ('Congressional', {'legislative', 'assembly_ballot'}),
}
GROUP_BY_TYPE = {kind: group for group, (_, types) in EVENT_GROUPS.items() for kind in types}


def filter_controls(events):
    counts = {group: sum(GROUP_BY_TYPE[e['type']] == group for e in events) for group in EVENT_GROUPS}
    options = ''.join(f'<option value="{group}">{escape(label)} ({counts[group]})</option>'
                      for group, (label, _) in EVENT_GROUPS.items() if counts[group])
    return f'''<div class="hist-filter panel" data-timeline-filter hidden>
<label for="timeline-category">Show records</label>
<select id="timeline-category"><option value="all">All records ({len(events)})</option>{options}</select>
<p role="status" aria-atomic="true"></p></div>'''


def rows(code, country):
    events = list(CUBA) if code == 'CUB' else []
    for contest in country['pres']:
        for kind, candkey, datekey in [('presidential', 'first', 'date'), ('runoff', 'run', 'runDate')]:
            candidates = contest.get(candkey)
            if not candidates:
                continue
            when = str(contest.get(datekey) or contest['year'])
            leader = max(candidates, key=lambda candidate: candidate[2])
            source = contest.get('src', 'Atlas presidential archive')
            caveat = contest.get('note')
            events.append({
                'date': when, 'type': kind,
                'title': 'First-round results' if kind == 'presidential' else 'Runoff results',
                'note': f'Leading candidate in this round: {leader[0].strip()} ({leader[2]:.2f}%).'
                        + (f' {caveat}' if caveat else ''),
                'source': source, 'url': valid_url(contest.get('url')) or SOURCES.get(source),
                'href': href_map(code, 'pres', pres_key(contest)),
            })
    for contest in country['leg']:
        when = str(contest.get('date') or f"{contest['year']}-{int(contest['month']):02d}")
        count = len(contest['areas'])
        events.append({
            'date': when, 'type': 'legislative', 'title': 'Lower-house constituency records',
            'note': f"{count:,} {'constituency' if count == 1 else 'constituencies'} in this archive record. Coverage can be partial; this is not a national vote or seat total.",
            'source': contest.get('src') or 'CLEA', 'url': valid_url(contest.get('url')) or SOURCES['CLEA'],
            'href': href_map(code, 'leg', contest['id'], '#districts'),
        })
    return sorted(events, key=lambda e: (e['date'], e['type']), reverse=True)


def date_text(when):
    parts = when.split('-')
    if len(parts) == 3:
        d = date.fromisoformat(when)
        return f'{d.day} {month_abbr[d.month]} {d.year}'
    if len(parts) == 2:
        year, month = map(int, parts)
        return f'{month_abbr[month]} {year}'
    return when


def event_html(event):
    source = event['source']
    source_html = f'<a href="{escape(event["url"])}">{escape(source)}</a>' if event.get('url') else escape(source)
    details = f' · <a href="{event["href"]}">Explore results</a>' if event.get('href') else ''
    return (f'<li class="hist-event panel" data-event="{event["type"]}" data-group="{GROUP_BY_TYPE[event["type"]]}">'
            f'<p class="hist-date"><time datetime="{event["date"]}">{date_text(event["date"])}</time></p>'
            f'<div><p class="hist-kind">{LABELS[event["type"]]}</p><h3>{escape(event["title"])}</h3>'
            f'<p>{escape(event["note"])}</p><p class="timeline-source">{source_html}{details}</p></div></li>')


def period(events):
    if not events:
        return 'No dated records yet'
    first, last = events[-1]['date'][:4], events[0]['date'][:4]
    return first if first == last else f'{first}–{last}'


def build_timelines(target, overlay, page_shell):
    votes = json.loads((overlay / 'regional-votes.json').read_text())
    folder = target / 'timelines'
    folder.mkdir(exist_ok=True)
    country_records = {code: rows(code, row) for code, row in votes.items()}
    groups = []
    for region, (slug, label) in REGION.items():
        codes = sorted((code for code in votes if votes[code]['region'] == region), key=lambda code: votes[code]['name'])
        links = ''.join(
            f'<li><a href="/timelines/{code.lower()}"><strong>{escape(votes[code]["name"])}</strong>'
            f'<small>{period(country_records[code])} · {"Extended history" if code in HISTORY else "Selected records"}</small></a></li>'
            for code in codes)
        groups.append(f'<section class="hist-era" id="{slug}"><h2>{label}</h2><ul class="timeline-directory">{links}</ul></section>')
    menu = ''.join(f'<a href="#{slug}">{label}</a>' for slug, label in REGION.values())
    intro = f'''<header><p class="eyebrow">Latin America Election Atlas</p><h1>Country election timelines</h1>
<p class="sub">Browse dated election records for all {len(votes)} countries in the Atlas. Each page distinguishes archived ballots from gaps in coverage.</p></header>
<nav class="hist-nav" aria-label="Regions">{menu}</nav>{''.join(groups)}'''
    (target / 'timelines.html').write_text(page_shell('Country election timelines', 'Browse election timelines across Latin America.', '/timelines', intro, CSS), encoding='utf-8')
    for code, country in votes.items():
        name, slug, events = escape(country['name']), code.lower(), country_records[code]
        decades = sorted({int(e['date'][:4]) // 10 * 10 for e in events}, reverse=True)
        jumps = ''.join(f'<a href="#years-{d}" data-decade-link="{d}">{d}s</a>' for d in decades)
        chapters = ''.join(
            f'<section id="years-{d}" class="hist-era" data-decade="{d}"><h2>{d}s</h2><ol>'
            + ''.join(event_html(e) for e in events if d <= int(e['date'][:4]) < d + 10)
            + '</ol></section>' for d in decades)
        extended = ''
        if code in HISTORY:
            years, url, desc = HISTORY[code]
            extended = f'<section class="hist-method hist-breakdown panel"><p class="eyebrow">Extended history · {years}</p><h2>Earlier elections and interruptions</h2><p>{desc}</p><p><a href="{url}">Open {name}’s extended history</a></p></section>'
        coverage_note = country.get('note', '')
        body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/timelines">All timelines</a>
<a href="/countries/{slug}">{name}</a><span aria-current="page">Timeline</span></nav>
<header><p class="eyebrow">Country election timeline</p><h1>{name} election timeline</h1>
<p class="sub">Recorded elections and institutional events, newest first.</p>
<p><a href="#timeline-records">Jump to dated records</a></p></header>
<section class="hist-method panel"><h2>Archive coverage</h2><p>{len(events)} dated entries · {period(events)}</p>
<p>This is a selected archive, not a list of every election held. A missing year is not evidence that voting stopped. A first-round leader is not necessarily the eventual winner.</p>
{f'<p>{escape(coverage_note)}</p>' if coverage_note else ''}
<p><a href="/countries/{slug}">Country results and voting trends</a> · <a href="/timelines/{slug}.json">Download timeline data</a></p></section>
{extended}<div id="timeline-records" data-timeline-records>{filter_controls(events)}
<nav class="hist-nav" aria-label="Jump to decade">{jumps}</nav>{chapters}</div>'''
        path = f'/timelines/{slug}'
        (folder / f'{slug}.html').write_text(page_shell(f'{name} election timeline', f'Browse dated election records for {name}.', path, body, CSS + FILTER_ASSET), encoding='utf-8')
        # Links from href_map are HTML-escaped for rendering, not for data consumers.
        payload = [dict(e, **({'href': e['href'].replace('&amp;', '&')} if 'href' in e else {})) for e in events]
        (folder / f'{slug}.json').write_text(json.dumps({
            'country': country['name'], 'code': code, 'scope': 'selected_archive_records', 'events': payload,
            'extended_history': HISTORY[code][1] if code in HISTORY else None,
        }, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
