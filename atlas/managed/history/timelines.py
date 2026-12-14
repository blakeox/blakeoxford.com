"""Comparable country timelines built from the same archives as country profiles."""
from calendar import month_abbr
from collections.abc import Mapping, Sequence
from datetime import date
from html import escape
import json
from pathlib import Path

from atlas_types import PageShell
from countries import COUNTRY_VIEW_ASSETS, REGION, SOURCES, country_map_defaults, country_views, href_map, pres_key, valid_url

from .seat_results import RESULTS as SEAT_RESULTS, SEAT_GAPS, render_seat_results, validate as validate_seat_results

COVERAGE = json.loads(Path(__file__).with_name('coverage.json').read_text(encoding='utf-8'))
CONGRESS = json.loads(Path(__file__).with_name('congress.json').read_text(encoding='utf-8'))
CSS = '<link rel="stylesheet" href="/history-v1.css">'
FILTER_ASSET = '<script type="module" src="/timeline-filter-v1.js"></script>'
HISTORY = {
    'ARG': ('1821–2023', '/argentina-history', 'From congressional selection and early elections through democratic interruptions and restoration.'),
    'CHL': ('1810–1990', '/chile-history', 'From the first congressional elections through military rule and the 1988 transition plebiscite.'),
    'BRA': ('1821–1993', '/brazil-history', 'From the Portuguese Cortes through the Estado Novo, military rule and the restoration of direct presidential elections.'),
}
CUBA = [
    {'date': '2023-03-26', 'type': 'assembly_ballot', 'title': 'National Assembly vote',
     'note': 'All 470 candidates were elected to 470 seats; reported turnout was 75.9%. These are not multiparty vote shares.',
     'chamber': 'unicameral', 'seats_at_stake': 470,
     'source': 'Cuban National Electoral Council results, published by Granma',
     'url': 'https://www.granma.cu/cuba/2023-03-30/resultados-finales-confirman-participacion-mayoritaria-del-pueblo-en-elecciones-nacionales-30-03-2023-22-03-05',
     'official_source': 'IPU election record supplied by the National Assembly',
     'official_url': 'https://data.ipu.org/parliament/CU/CU-LC01/election/CU-LC01-E20230326/'},
    {'date': '2023-04-19', 'type': 'indirect', 'title': 'Assembly re-elects Miguel Díaz-Canel',
     'note': 'The National Assembly voted for the president. This was not a direct presidential ballot.',
     'source': 'Associated Press report on the Assembly vote',
     'url': 'https://www.pbs.org/newshour/world/cubas-parliament-ratifies-president-diaz-canel-for-new-5-year-term'},
]
COVERAGE_LABELS = {
    'election_interruption': 'Regular election not held',
    'restricted_ballot': 'Restricted ballot held',
    'archive_gap': 'Results not indexed here',
}
LABELS = {**COVERAGE_LABELS, 'presidential': 'Presidential vote', 'runoff': 'Presidential runoff',
          'legislative': 'Lower-house or unicameral vote', 'senate': 'Senate vote', 'assembly_ballot': 'National Assembly ballot',
          'indirect': 'Chosen by Assembly'}


EVENT_GROUPS = {
    'presidential': ('Presidential', {'presidential', 'runoff', 'indirect'}),
    'congressional': ('Congressional', {'legislative', 'senate', 'assembly_ballot'}),
    'context': ('Interruptions & gaps', set(COVERAGE_LABELS)),
}
GROUP_BY_TYPE = {kind: group for group, (_, types) in EVENT_GROUPS.items() for kind in types}


def filter_controls(events: Sequence[Mapping[str, str]]) -> str:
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
                'href': (f'/countries/cri/presidential-{when[:4]}' if code == 'CRI' and kind == 'presidential' and when in {'2022-02-06', '2026-02-01'}
                         else href_map(code, 'pres', pres_key(contest))),
            })
    if code == 'PER':
        from peru_2026 import load_peru_2026, RUNOFF_SOURCE
        first_source = load_peru_2026()['source']
        extra = [
            {'date': '2026-04-12', 'type': 'presidential', 'title': 'First-round results',
             'note': 'Fuerza Popular led the first round; the tribunal reports organization totals, including overseas votes.',
             'source': 'JNE signed first-round proclamation', 'url': first_source, 'href': '/countries/per/presidential-2026'},
            {'date': '2026-06-07', 'type': 'runoff', 'title': 'Runoff results',
             'note': 'Keiko Fujimori won the certified runoff with 50.135% of valid votes.',
             'source': 'JNE Resolution 1625-2026', 'url': RUNOFF_SOURCE, 'href': '/countries/per/presidential-2026#runoff'},
        ]
        existing = {(event['date'], event['type']) for event in events}
        events.extend(event for event in extra if (event['date'], event['type']) not in existing)
    if code == 'BRA':
        from comparison.regional import brazil_2026_ballots
        for item, kind in zip(brazil_2026_ballots(), ('presidential', 'runoff'), strict=True):
            events = [event for event in events if (event['date'], event['type']) != (item['date'], kind)]
            leader = max(item['candidates'], key=lambda candidate: candidate['votes'])
            events.append({
                'date': item['date'], 'type': kind,
                'title': 'First-round results' if kind == 'presidential' else 'Runoff results',
                'note': f"National leader: {leader['candidate']} ({leader['share_pct']:.2f}% of valid votes).",
                'source': item['source']['label'], 'url': item['source']['url'], 'href': item['detail_href'],
            })
    congress = CONGRESS.get(code, {})
    verified = {row['date'][:7]: row for row in congress.get('contests', [])}
    lower_months = [f"{e['year']}-{int(e['month']):02d}" for e in country['leg']]
    qualified_lower = set()
    for contest in country['leg']:
        when = str(contest.get('date') or f"{contest['year']}-{int(contest['month']):02d}")
        count = len(contest['areas'])
        election = verified.get(when[:7], {}) if lower_months.count(when[:7]) == 1 else {}
        if len(when) == 10 and election.get('date') != when:
            election = {}
        if election:
            qualified_lower.add(when[:7])
        events.append({
            'date': election.get('date', when), 'type': 'legislative', 'title': 'Legislative constituency results',
            'chamber': ('unicameral' if election.get('unicameral') else 'lower') if election else 'lower_or_unicameral',
            'note': f"{count:,} {'constituency' if count == 1 else 'constituencies'} in this archive record. Coverage can be partial; this is not a national vote or seat total." + (f" {election['lower_scope']}" if election.get('lower_scope') else ''),
            'source': contest.get('src') or 'CLEA', 'url': valid_url(contest.get('url')) or SOURCES['CLEA'],
            'href': href_map(code, 'leg', contest['id'], '#districts'),
            **({'seats_at_stake': election['lower']} if election.get('lower') is not None else {}),
            **({'official_url': election['url'], 'official_source': congress['source']} if election else {}),
            **({'rules_url': election['rules_url']} if election.get('rules_url') else {}),
            **({'official_results_status': election['result_status']} if election.get('result_status') else {}),
        })
    for when, election in verified.items():
        for chamber, label, event_type in [('lower', 'Lower-house election', 'legislative'), ('upper', 'Senate election', 'senate')]:
            if chamber not in election or (chamber == 'lower' and when in qualified_lower):
                continue
            item = {
                'date': election['date'], 'type': event_type, 'title': 'National Assembly election' if election.get('unicameral') else label,
                'chamber': 'upper' if chamber == 'upper' else 'unicameral' if election.get('unicameral') else 'lower',
                'note': election.get(f'{chamber}_scope', ''),
                'source': congress['source'], 'url': election['url'],
            }
            if election[chamber] is not None:
                item['seats_at_stake'] = election[chamber]
            if election.get('rules_url'):
                item['rules_url'] = election['rules_url']
            if election.get('result_status'):
                item['official_results_status'] = election['result_status']
            events.append(item)
    return sorted(events, key=lambda e: (e['date'], e['type']), reverse=True)


def coverage_rows(code, elections):
    # Only assert an archive gap for an individually sourced election, never from
    # missing years. Retire the note when results enter the regular timeline.
    return [event for event in COVERAGE.get(code, [])
            if event['type'] != 'archive_gap' or not any(
                row['type'] == event['archive_type'] and (
                    event['date'].startswith(row['date']) or row['date'].startswith(event['date'])
                ) for row in elections
            )]



def date_text(when: str) -> str:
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
    official = (f' · <a href="{escape(event["official_url"])}">Official source: {escape(event["official_source"])}</a>'
                if event.get('official_url') else '')
    rules = f' · <a href="{escape(event["rules_url"])}">Election rules and seats</a>' if event.get('rules_url') else ''
    kind = {'lower': 'Lower-house vote', 'unicameral': 'Unicameral legislature vote'}.get(event.get('chamber'), LABELS[event['type']])
    seats = f'<p><strong>{event["seats_at_stake"]:,} seats at stake</strong></p>' if 'seats_at_stake' in event else ''
    note = ' '.join(part for part in (event['note'], event.get('official_results_status')) if part)
    timing = f'<time datetime="{event["date"]}">{date_text(event["date"])}</time>'
    if event.get('end'):
        timing += f' to <time datetime="{event["end"]}">{date_text(event["end"])}</time>'
    break_class = ' hist-break' if event['type'] in COVERAGE_LABELS else ''
    return (f'<li class="hist-event panel{break_class}" data-event="{event["type"]}" data-group="{GROUP_BY_TYPE[event["type"]]}">'
            f'<p class="hist-date">{timing}</p>'
            f'<div><p class="hist-kind">{kind}</p><h3>{escape(event["title"])}</h3>'
            f'{seats}{f"<p>{escape(note)}</p>" if note else ""}<p class="timeline-source">{source_html}{official}{details}{rules}</p></div></li>')


def period(events):
    if not events:
        return 'No dated records yet'
    first, last = events[-1]['date'][:4], events[0]['date'][:4]
    return first if first == last else f'{first}–{last}'


def build_timelines(target: Path, overlay: Path, page_shell: PageShell) -> None:
    validate_seat_results(CONGRESS)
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
<p class="sub">Browse dated election records for all {len(votes)} countries in the Atlas. Browse presidential ballots, congressional elections by chamber, and gaps in the archive.</p></header>
<nav class="hist-nav" aria-label="Regions">{menu}</nav>{''.join(groups)}'''
    (target / 'timelines.html').write_text(page_shell('Country election timelines', 'Browse election timelines across Latin America.', '/timelines', intro, CSS), encoding='utf-8')
    for code, country in votes.items():
        name, slug, events = escape(country['name']), code.lower(), country_records[code]
        map_defaults = country_map_defaults(country)
        seat_results = SEAT_RESULTS.get(code, [])
        seat_gap = SEAT_GAPS.get(code, '') if not seat_results else ''
        seat_gap_html = f'<section class="hist-method panel"><h2>Party seat coverage</h2><p>{escape(seat_gap)}</p></section>' if seat_gap else ''
        congress_events = [e for e in events if e['type'] in ('legislative', 'senate', 'assembly_ballot')]
        congress_path = f'/timelines/{slug}/congress'
        congress_folder = folder / slug
        congress_folder.mkdir(exist_ok=True)
        chambers = [
            ('house', 'Lower house or unicameral legislature', [e for e in congress_events if e['type'] != 'senate']),
            ('senate', 'Senate', [e for e in congress_events if e['type'] == 'senate']),
        ]
        chamber_links = ''.join(f'<a href="#{key}">{title} ({len(entries)})</a>' for key, title, entries in chambers)
        if seat_results:
            chamber_links = '<a href="#seat-results">Seats won by party</a>' + chamber_links
        chamber_sections = ''.join(
            f'<section class="hist-era" id="{key}"><h2>{title}</h2>'
            + ('<ol>' + ''.join(event_html(e) for e in entries) + '</ol>' if entries else '<p>No records for this chamber in this archive. This can mean it does not exist, was not elected directly, or has not yet been indexed.</p>')
            + '</section>' for key, title, entries in chambers)
        congress_body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/timelines">All timelines</a>
<a href="/timelines/{slug}">{name} timeline</a><span aria-current="page">Congress</span></nav>
<header><p class="eyebrow">Country election timeline</p><h1>{name} congressional elections</h1>
<p class="sub">Legislative election records by chamber, newest first. Seats at stake are the seats voters were electing, not seats won by a party or the full chamber size.</p></header>
{country_views(code, country['name'], 'congress', **map_defaults)}
<nav class="hist-nav" aria-label="Chambers">{chamber_links}</nav>
{render_seat_results(seat_results, date_text)}{seat_gap_html}{chamber_sections}<p><a href="/timelines/{slug}.json">Download full timeline data</a></p>'''
        (congress_folder / 'congress.html').write_text(page_shell(f'{name} congressional elections', f'Browse legislative elections by chamber for {name}.', congress_path, congress_body, CSS + COUNTRY_VIEW_ASSETS), encoding='utf-8')
        contextual = coverage_rows(code, events)
        timeline = sorted(events + contextual, key=lambda e: (e['date'], e['type']), reverse=True)
        decades = sorted({int(e['date'][:4]) // 10 * 10 for e in timeline}, reverse=True)
        jumps = ''.join(f'<a href="#years-{d}" data-decade-link="{d}">{d}s</a>' for d in decades)
        chapters = ''.join(
            f'<section id="years-{d}" class="hist-era" data-decade="{d}"><h2>{d}s</h2><ol>'
            + ''.join(event_html(e) for e in timeline if d <= int(e['date'][:4]) < d + 10)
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
{country_views(code, country['name'], 'timeline', **map_defaults)}
<section class="hist-method panel"><h2>Archive coverage</h2><p>{len(events)} election {'entry' if len(events) == 1 else 'entries'} · {period(events)}{f' · {len(contextual)} historical context {"entry" if len(contextual) == 1 else "entries"}' if contextual else ''}</p>
<p>This is a selected archive, not a list of every election held. A missing year is not evidence that voting stopped. A first-round leader is not necessarily the eventual winner.</p>
<ul class="hist-coverage-key">
<li><strong>Regular election not held:</strong> a sourced interruption for specific offices; other ballots may have occurred.</li>
<li><strong>Restricted ballot held:</strong> a ballot occurred, but rules or conditions limited competition or oversight.</li>
<li><strong>Results not indexed here:</strong> a documented election occurred, but its returns are missing from this timeline’s regular results.</li>
</ul>
{f'<p>{escape(coverage_note)}</p>' if coverage_note else ''}
<p><a href="/countries/{slug}">Country results and voting trends</a> · <a href="{congress_path}">Congressional elections by chamber</a> · <a href="/timelines/{slug}.json">Download timeline data</a></p></section>
{extended}<div id="timeline-records" data-timeline-records>{filter_controls(timeline)}
<nav class="hist-nav" aria-label="Jump to decade">{jumps}</nav>{chapters}</div>'''
        path = f'/timelines/{slug}'
        (folder / f'{slug}.html').write_text(page_shell(f'{name} election timeline', f'Browse dated election records for {name}.', path, body, CSS + COUNTRY_VIEW_ASSETS + FILTER_ASSET), encoding='utf-8')
        # Links from href_map are HTML-escaped for rendering, not for data consumers.
        payload = [dict(e, **({'href': e['href'].replace('&amp;', '&')} if 'href' in e else {})) for e in timeline]
        (folder / f'{slug}.json').write_text(json.dumps({
            'country': country['name'], 'code': code, 'scope': 'selected_archive_records', 'events': payload,
            'coverage_categories': COVERAGE_LABELS,
            'extended_history': HISTORY[code][1] if code in HISTORY else None,
            'congress_href': congress_path,
            **({'congress_seat_results': seat_results} if seat_results else {}),
            **({'congress_seat_coverage_note': seat_gap} if seat_gap else {}),
        }, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
