"""Source-backed election profiles outside the existing Latin American datasets."""
from collections import Counter
from fractions import Fraction
from html import escape
import json
import math
from pathlib import Path
from urllib.parse import urlsplit

from atlas_types import PageShell

HERE = Path(__file__).resolve().parent


def build_world(target: Path, page_shell: PageShell) -> None:
    target = Path(target)
    result = json.loads((HERE / 'world' / 'angola-2022.json').read_text(encoding='utf-8'))
    parties = result['parties']
    if (type(result['valid']) is not int or result['valid'] <= 0 or
            sum(p['votes'] for p in parties) != result['valid'] or
            sum(p['seats'] for p in parties) != result['total_seats'] or
            result['valid'] + result['blank'] + result['invalid'] != result['ballots'] or
            any(type(p['votes']) is not int or p['votes'] < 0 or type(p['seats']) is not int or p['seats'] < 0
                or type(p['reported_share']) not in (int, float) or not math.isfinite(p['reported_share'])
                or abs(p['reported_share'] - 100 * p['votes'] / result['valid']) > .01 for p in parties)):
        raise ValueError('Angola election totals do not reconcile')
    for key in ('source', 'observation'):
        url = urlsplit(result[key])
        if url.scheme != 'https' or not url.netloc:
            raise ValueError('Invalid Angola source URL')
    rows = ''.join(f'<tr><th scope="row">{escape(p["name"])}</th><td>{p["votes"]:,}</td>'
                   f'<td>{p["reported_share"]:.2f}%</td><td>{p["seats"]}</td></tr>' for p in parties)
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/compare-countries">Compare countries</a><span aria-current="page">Angola</span></nav>
<header><p class="eyebrow">Portuguese-speaking world · Africa</p><h1>Angola</h1>
<p class="sub">Explore the 2022 national election. This initial profile contains one national result; subnational returns and other years are not yet indexed.</p></header>
<section class="panel world-panel" id="results"><h2>General election · 24 August 2022</h2>
<p>Voters chose party lists for the National Assembly. The head of the most-voted national list became president; this was not a separate presidential ballot.</p>
<dl class="world-stats"><div><dt>Registered electors</dt><dd>{result['registered']:,}</dd></div><div><dt>Ballots cast</dt><dd>{result['ballots']:,}</dd></div><div><dt>Valid votes</dt><dd>{result['valid']:,}</dd></div><div><dt>Assembly seats</dt><dd>{result['total_seats']}</dd></div></dl>
<div class="world-table" tabindex="0" role="region" aria-label="Angola national party results"><table><caption>Official final national party votes and seats</caption><thead><tr><th scope="col">Party or coalition</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th><th scope="col">Seats</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>Shares are as published by the electoral commission and use the {result['valid']:,} valid votes. Calculating shares from the published counts with conventional rounding gives P-NJANGO 0.43%, rather than the commission's 0.42%. The {result['blank']:,} blank and {result['invalid']:,} invalid ballots are excluded. Seats are the election allocation, not current party composition.</p>
<p>Opposition parties challenged the announced results; the Constitutional Court later dismissed an appeal brought by UNITA. The observation report describes the complaints and process; the result table does not assess those claims.</p>
<p><a href="{escape(result['source'], quote=True)}">National Electoral Commission: final tabulation</a> · <a href="{escape(result['observation'], quote=True)}">SADC election observation report</a> · <a href="/world/ago-2022.json">Download result JSON</a></p></section>'''
    folder = target / 'world'
    folder.mkdir(exist_ok=True)
    (folder / 'ago.html').write_text(page_shell('Angola · Election Atlas', 'Angola’s 2022 national election, official votes and seats.', '/world/ago', body, '<link rel="stylesheet" href="/world-v1.css">'), encoding='utf-8')
    (folder / 'ago-2022.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    for asset in ('world-v1.css', 'world-v2.css'):
        (target / asset).write_text((HERE / 'world' / asset).read_text(), encoding='utf-8')
    build_cabo_verde(target, page_shell)
    profiles = (
        ('ago', 'Angola'), ('cpv', 'Cabo Verde'), ('gnq', 'Equatorial Guinea'),
        ('gnb', 'Guinea-Bissau'), ('moz', 'Mozambique'), ('stp', 'São Tomé and Príncipe'),
        ('tls', 'Timor-Leste'),
    )
    if {slug for slug, _ in profiles} != {path.stem for path in folder.glob('*.html')}:
        raise ValueError('World directory and published country profiles differ')
    links = ''.join(f'<li><a href="/world/{slug}">{escape(name)}</a></li>' for slug, name in profiles)
    directory = (
        '<header><p class="eyebrow">Outside Latin America</p><h1>World election profiles</h1>'
        '<p class="sub">Selected elections with official sources. These profiles sit outside the Latin America totals.</p></header>'
        '<section class="panel world-panel"><h2>Countries covered</h2><ul>' + links + '</ul></section>'
    )
    (target / 'world.html').write_text(page_shell(
        'World election profiles · Election Atlas', 'Browse selected election profiles outside Latin America.',
        '/world', directory, '<link rel="stylesheet" href="/world-v2.css">'), encoding='utf-8')


def build_cabo_verde(target: Path, page_shell: PageShell) -> None:
    result = json.loads((HERE / 'world' / 'cabo-verde-2026.json').read_text(encoding='utf-8'))
    parties = result['parties']
    districts = result['constituencies']
    valid = result['valid_party_votes']
    if (type(valid) is not int or valid <= 0 or len(districts) != 13 or
            len({row['name'] for row in districts}) != 13 or
            sum(row['votes'] for row in parties) != valid or
            sum(row['seats'] for row in parties) != result['total_seats'] or
            any(len(row['seats']) != 3 or any(type(n) is not int or n < 0 for n in row['seats']) for row in districts) or
            any(type(row['valid']) is not int or row['valid'] <= 0 or
                any(type(row[k]) is not int or row[k] < 0 for k in ('registered', 'ballots', 'blank', 'invalid')) or
                len(row['votes']) != 5 or any(n is not None and (type(n) is not int or n < 0) for n in row['votes']) or
                sum(n for n in row['votes'] if n is not None) != row['valid'] or row['valid'] + row['blank'] + row['invalid'] != row['ballots']
                or row['ballots'] > row['registered'] for row in districts) or
            any(sum(row[key] for row in districts) != result[key] for key in ('registered', 'ballots', 'blank', 'invalid')) or
            [sum(row['votes'][i] for row in districts if row['votes'][i] is not None) for i in range(5)] != [row['votes'] for row in parties] or
            [sum(row['seats'][i] for row in districts) for i in range(3)] != [row['seats'] for row in parties[:3]] or
            any(type(p['votes']) is not int or p['votes'] < 0 or type(p['seats']) is not int or p['seats'] < 0
                or type(p['reported_share']) not in (int, float) or not math.isfinite(p['reported_share'])
                or abs(p['reported_share'] - 100 * p['votes'] / valid) > .01 for p in parties)):
        raise ValueError('Cabo Verde election totals do not reconcile')
    for key in ('source', 'context'):
        url = urlsplit(result[key])
        if url.scheme != 'https' or not url.netloc:
            raise ValueError('Invalid Cabo Verde source URL')
    rows = ''.join(f'<tr><th scope="row">{escape(p["name"])}</th><td>{p["votes"]:,}</td>'
                   f'<td>{p["reported_share"]:.2f}%</td><td>{p["seats"]}</td></tr>' for p in parties)
    seats = ''.join(f'<tr><th scope="row">{escape(row["name"])}</th>'
                    + ''.join(f'<td>{n}</td>' for n in row['seats']) + '</tr>' for row in districts)
    details = []
    for row in districts:
        breakdown = ''.join(f'<tr><th scope="row">{escape(party["name"])}</th>'
                            + (f'<td>{votes:,}</td><td>{100 * votes / row["valid"]:.2f}%</td>' if votes is not None
                               else '<td>Not reported</td><td>Not reported</td>') + '</tr>'
                            for party, votes in zip(parties, row['votes']))
        details.append(f'''<details class="world-district"><summary>{escape(row['name'])}</summary>
<p>{row['registered']:,} registered · {row['ballots']:,} ballots · {row['valid']:,} valid votes</p>
<div class="world-table" tabindex="0" role="region" aria-label="{escape(row['name'], quote=True)} party votes"><table><caption>{escape(row['name'])}: votes by party</caption><thead><tr><th scope="col">Party</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th></tr></thead><tbody>{breakdown}</tbody></table></div></details>''')
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/compare-countries">Compare countries</a><span aria-current="page">Cabo Verde</span></nav>
<header><p class="eyebrow">Portuguese-speaking world · Africa</p><h1>Cabo Verde</h1>
<p class="sub">Explore the 2026 national legislative results and vote and seat allocations across the 13 electoral constituencies. <a href="/world/cpv/presidential">Explore the 2026 presidential election by constituency</a>.</p></header>
<section class="panel world-panel" id="results"><h2>Legislative election · 17 May 2026</h2>
<p>Voters elected the National Assembly; this was not a direct presidential election. Party shares below use the {valid:,} votes in the five published national party totals.</p>
<div class="world-table" tabindex="0" role="region" aria-label="Cabo Verde national party results"><table><caption>Official final national party votes and seats</caption><thead><tr><th scope="col">Party</th><th scope="col">Votes</th><th scope="col">Reported share</th><th scope="col">Seats</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>The official bulletin records {result['ballots']:,} ballots from {result['registered']:,} registered electors, with {result['blank']:,} blank and {result['invalid']:,} invalid ballots. A separate commission web announcement says 193,335 voters; this profile follows the published bulletin, whose constituency and ballot totals reconcile.</p>
<p><a href="{escape(result['source'], quote=True)}">Official bulletin: final results</a> · <a href="{escape(result['context'], quote=True)}">Election commission announcement</a> · <a href="/world/cpv-2026.json">Download result JSON</a></p></section>
<section class="panel world-panel" id="constituencies"><h2>Seats by constituency</h2><p>These are seats won, not vote shares. The final three constituencies represent voters abroad. PTS and PP did not win seats in the national result.</p>
<div class="world-table" tabindex="0" role="region" aria-label="Cabo Verde constituency seat allocations"><table><caption>Seats won by constituency and party</caption><thead><tr><th scope="col">Constituency</th><th scope="col">PAICV</th><th scope="col">MpD</th><th scope="col">UCID</th></tr></thead><tbody>{seats}</tbody></table></div></section>
<section class="panel world-panel" id="local-votes"><h2>Votes by constituency</h2><p>Open a constituency to compare party votes. Percentages use valid votes within that constituency, not all ballots cast. Blank source cells are shown as not reported.</p>{''.join(details)}</section>'''
    folder = target / 'world'
    (folder / 'cpv.html').write_text(page_shell('Cabo Verde · Election Atlas', 'Cabo Verde’s 2026 legislative election and constituency seats.', '/world/cpv', body, '<link rel="stylesheet" href="/world-v2.css">'), encoding='utf-8')
    (folder / 'cpv-2026.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    build_timor_leste(target, page_shell)
    build_mozambique(target, page_shell)
    build_guinea_bissau(target, page_shell)
    build_sao_tome(target, page_shell)
    build_equatorial_guinea(target, page_shell)


def build_timor_leste(target: Path, page_shell: PageShell) -> None:
    result = json.loads((HERE / 'world' / 'timor-leste-2023.json').read_text(encoding='utf-8'))
    parties = result['parties']
    valid = result['valid']
    categories = ('valid', 'blank', 'invalid', 'rejected', 'abandoned')
    if (len(parties) != 17 or len({p['name'] for p in parties}) != 17 or
            any(type(result[k]) is not int or result[k] < 0 for k in (*categories, 'voters', 'registered')) or
            valid <= 0 or sum(result[k] for k in categories) != result['voters'] or
            result['voters'] > result['registered'] or
            any(type(p['votes']) is not int or p['votes'] < 0 or type(p['seats']) is not int or p['seats'] < 0 for p in parties) or
            sum(p['votes'] for p in parties) != valid or sum(p['seats'] for p in parties) != result['total_seats']):
        raise ValueError('Timor-Leste election totals do not reconcile')
    for key in ('source', 'observation'):
        url = urlsplit(result[key])
        if url.scheme != 'https' or not url.netloc:
            raise ValueError('Invalid Timor-Leste source URL')
    eligible = [p for p in parties if p['votes'] * 100 >= result['threshold_pct'] * valid]
    quotients = sorted(((Fraction(p['votes'], divisor), p['name']) for p in eligible
                        for divisor in range(1, result['total_seats'] + 1)), reverse=True)
    if len(quotients) <= result['total_seats'] or quotients[result['total_seats'] - 1][0] == quotients[result['total_seats']][0]:
        raise ValueError('Timor-Leste seat allocation requires tie review')
    awards = Counter(name for _, name in quotients[:result['total_seats']])
    if any(awards[p['name']] != p['seats'] for p in parties):
        raise ValueError('Timor-Leste seat allocation does not reconcile')
    rows = ''.join(f'<tr><th scope="row">{escape(p["name"])}</th><td>{p["votes"]:,}</td>'
                   f'<td>{100 * p["votes"] / valid:.2f}%</td><td>{p["seats"]}</td></tr>'
                   for p in sorted(parties, key=lambda p: -p['votes']))
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/compare-countries">Compare countries</a><span aria-current="page">Timor-Leste</span></nav>
<header><p class="eyebrow">Portuguese-speaking world · Southeast Asia</p><h1>Timor-Leste</h1>
<p class="sub">Explore the 2023 national parliamentary result and <a href="/world/tls/presidential">2022 presidential results by runoff area</a>. Parliamentary local returns are not yet indexed.</p></header>
<section class="panel world-panel" id="results"><h2>National Parliament · 21 May 2023</h2>
<p>This party-list election filled 65 parliamentary seats; it was not a direct presidential ballot. Parties needed at least 4% of valid votes to qualify for seats, which were allocated using D’Hondt.</p>
<div class="world-table" tabindex="0" role="region" aria-label="Timor-Leste national party results"><table><caption>Final national party votes and seats</caption><thead><tr><th scope="col">Party</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th><th scope="col">Seats</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>Shares are calculated from {valid:,} valid votes and rounded to two decimals; the gazette prints one decimal. The court records {result['voters']:,} voters and {result['registered']:,} registered electors, including {result['blank']:,} blank, {result['invalid']:,} invalid, {result['rejected']:,} rejected and {result['abandoned']:,} abandoned ballots.</p>
<p><a href="{escape(result['source'], quote=True)}#page=2">Court of Appeal decision in the official gazette</a> · <a href="{escape(result['observation'], quote=True)}">ANFREL election observation report</a> · <a href="/world/tls-2023.json">Download result JSON</a></p></section>'''
    folder = Path(target) / 'world'
    folder.mkdir(exist_ok=True)
    (folder / 'tls.html').write_text(page_shell('Timor-Leste · Election Atlas', 'Timor-Leste’s 2023 parliamentary election.', '/world/tls', body, '<link rel="stylesheet" href="/world-v2.css">'), encoding='utf-8')
    (folder / 'tls-2023.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def build_mozambique(target: Path, page_shell: PageShell) -> None:
    result = json.loads((HERE / 'world' / 'mozambique-2024.json').read_text(encoding='utf-8'))
    candidates = result['candidates']
    districts = result['constituencies']
    parties = result['parties']
    if (len(candidates) != 4 or len(districts) != 13 or len(parties) != 4 or
            len({d['name'] for d in districts}) != 13 or
            any(type(result[k]) is not int or result[k] < 0 for k in
                ('registered', 'presidential_voters', 'legislative_voters', 'valid', 'blank', 'invalid')) or
            result['valid'] <= 0 or result['presidential_voters'] > result['registered'] or
            result['legislative_voters'] > result['registered'] or
            result['valid'] + result['blank'] + result['invalid'] != result['presidential_voters'] or
            any(type(c['votes']) is not int or c['votes'] < 0 or
                abs(c['reported_share'] - 100*c['votes']/result['valid']) > .01 for c in candidates) or
            sum(c['votes'] for c in candidates) != result['valid'] or
            any(len(d['seats']) != len(parties) or any(type(s) is not int or s < 0 for s in d['seats']) for d in districts) or
            [sum(d['seats']) for d in districts] != [13, 21, 48, 42, 23, 16, 19, 15, 18, 23, 10, 1, 1] or
            [sum(d['seats'][i] for d in districts) for i in range(4)] != [171, 43, 28, 8]):
        raise ValueError('Mozambique election totals do not reconcile')
    for key in ('source', 'observation'):
        url = urlsplit(result[key])
        if url.scheme != 'https' or not url.netloc:
            raise ValueError('Invalid Mozambique source URL')
    rows = ''.join(f'<tr><th scope="row">{escape(c["name"])}</th><td>{c["votes"]:,}</td><td>{c["reported_share"]:.2f}%</td></tr>' for c in candidates)
    seat_rows = ''.join(f'<tr><th scope="row">{escape(d["name"])}</th>' + ''.join(f'<td>{n}</td>' for n in d['seats']) + f'<td>{sum(d["seats"])}</td></tr>' for d in districts)
    headers = ''.join(f'<th scope="col">{escape(p)}</th>' for p in parties)
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/compare-countries">Compare countries</a><span aria-current="page">Mozambique</span></nav>
<header><p class="eyebrow">Portuguese-speaking world · Africa</p><h1>Mozambique</h1><p class="sub">Explore the court-validated 2024 presidential result and Assembly seats by electoral constituency. Other years and local vote totals are not yet indexed.</p></header>
<section class="panel world-panel" id="results"><h2>Presidential election · 9 October 2024</h2>
<p>The Constitutional Council revised the electoral commission’s earlier results and declared Daniel Chapo elected. Opposition parties rejected the final result; the EU election observation mission documented serious irregularities. These are the court-validated figures, not an independent verification of each vote.</p>
<div class="world-table" tabindex="0" role="region" aria-label="Mozambique presidential results"><table><caption>Final presidential votes and reported shares</caption><thead><tr><th scope="col">Candidate</th><th scope="col">Votes</th><th scope="col">Share of valid votes</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>The court reported {result['presidential_voters']:,} presidential voters, including {result['valid']:,} valid, {result['blank']:,} blank and {result['invalid']:,} invalid votes, from {result['registered']:,} registered electors. Percentages are those reported by the court.</p>
<p><a href="{escape(result['source'], quote=True)}#page=32">Constitutional Council ruling, pages 32–34</a> · <a href="{escape(result['observation'], quote=True)}">EU election observation report</a> · <a href="/world/moz-2024.json">Download result JSON</a></p></section>
<section class="panel world-panel" id="constituencies"><h2>Assembly seats by constituency</h2><p>The simultaneous legislative election had {result['legislative_voters']:,} voters and allocated 250 seats. Africa abroad and Rest of world abroad represent overseas constituencies. The court’s table reports seats, not party vote totals; zero means no seat was allocated to that party in the published table.</p>
<div class="world-table" tabindex="0" role="region" aria-label="Mozambique constituency seat allocations"><table><caption>Court-validated seats by constituency and party</caption><thead><tr><th scope="col">Constituency</th>{headers}<th scope="col">Total</th></tr></thead><tbody>{seat_rows}</tbody></table></div></section>'''
    folder = Path(target) / 'world'
    folder.mkdir(exist_ok=True)
    (folder / 'moz.html').write_text(page_shell('Mozambique · Election Atlas', 'Mozambique’s 2024 presidential results and Assembly constituency seats.', '/world/moz', body, '<link rel="stylesheet" href="/world-v2.css">'), encoding='utf-8')
    (folder / 'moz-2024.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def build_guinea_bissau(target: Path, page_shell: PageShell) -> None:
    result = json.loads((HERE / 'world' / 'guinea-bissau-2023.json').read_text(encoding='utf-8'))
    districts, parties = result['constituencies'], result['parties']
    if (result['date'] != '2023-06-04' or result['registered'] != 893618 or result['total_seats'] != 102 or
            len(parties) != 5 or len({p['name'] for p in parties}) != 5 or
            any(type(p['votes']) is not int or p['votes'] < 0 or type(p['seats']) is not int or p['seats'] < 0 or
                type(p['printed_share']) not in (int, float) or not math.isfinite(p['printed_share']) or
                not 0 <= p['printed_share'] <= 100 for p in parties) or
            sum(p['seats'] for p in parties) != 102 or
            [d['number'] for d in districts] != list(range(1, 30)) or
            sum(d['seats'] for d in districts) != 102 or
            sum(d['registered'] for d in districts) != result['registered'] or
            sum(d['voters'] for d in districts) != 710233 or result['voters'] != 711058):
        raise ValueError('Guinea-Bissau national and constituency coverage does not reconcile')
    for d in districts:
        lists = d['lists']
        if (d['source_page'] != d['number'] + 3 or
                any(type(d[k]) is not int or d[k] < 0 for k in ('registered', 'voters', 'valid', 'blank', 'invalid', 'protested', 'seats')) or
                d['voters'] > d['registered'] or len({p['name'] for p in lists}) != len(lists) or
                any(type(p['votes']) is not int or p['votes'] < 0 or type(p['seats']) is not int or p['seats'] < 0 for p in lists) or
                sum(p['seats'] for p in lists) != d['seats'] or
                sum(p['votes'] for p in lists) - d['valid'] != (100 if d['number'] == 16 else 0) or
                d['voters'] - sum(d[k] for k in ('valid', 'blank', 'invalid', 'protested')) != (1 if d['number'] == 11 else 0)):
            raise ValueError('Guinea-Bissau constituency figures do not reconcile with documented exceptions')
        quotients = sorted(((Fraction(p['votes'], divisor), p['name']) for p in lists
                            for divisor in range(1, d['seats'] + 1)), reverse=True)
        if len(quotients) <= d['seats'] or quotients[d['seats'] - 1][0] == quotients[d['seats']][0]:
            raise ValueError('Guinea-Bissau constituency allocation requires tie review')
        allocated = Counter(name for _, name in quotients[:d['seats']])
        if any(allocated[p['name']] != p['seats'] for p in lists):
            raise ValueError('Guinea-Bissau constituency seat allocation does not reconcile')
    if any(sum(p['seats'] for d in districts for p in d['lists'] if p['name'] == national['name']) != national['seats'] for national in parties):
        raise ValueError('Guinea-Bissau constituency and gazette seat totals differ')
    for key in ('gazette', 'presentation', 'transcription'):
        url = urlsplit(result[key])
        if url.scheme != 'https' or not url.netloc:
            raise ValueError('Invalid Guinea-Bissau source URL')
    national = ''.join(f'<tr><th scope="row">{escape(p["name"])}</th><td>{p["votes"]:,}</td><td>{p["printed_share"]:.2f}%</td><td>{p["seats"]}</td></tr>' for p in parties)
    details = []
    for d in districts:
        items = ''.join(f'<tr><th scope="row">{escape(p["name"])}</th><td>{p["votes"]:,}</td><td>{p["seats"]}</td></tr>' for p in d['lists'])
        notice = ('<p>The list votes exceed the printed valid-vote total by 100.</p>' if d['number'] == 16 else
                  '<p>The printed ballot categories add to one fewer than the reported voters.</p>' if d['number'] == 11 else '')
        details.append(f'''<details class="world-district" id="constituency-{d['number']}"><summary>{d['number']:02d} · {escape(d['name'])}{' · Overseas' if d['number'] in (22, 23) else ''}</summary>
<p>{d['registered']:,} registered · {d['voters']:,} voters · {d['valid']:,} printed valid votes · {d['seats']} seats</p>{notice}
<div class="world-table" tabindex="0" role="region" aria-label="Constituency {d['number']} list results"><table><caption>Constituency {d['number']}: votes and seats</caption><thead><tr><th scope="col">List</th><th scope="col">Votes</th><th scope="col">Seats</th></tr></thead><tbody>{items}</tbody></table></div>
<p><a href="{escape(result['presentation'], quote=True)}#page={d['source_page']}">Commission slide for constituency {d['number']}</a></p></details>''')
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/compare-countries">Compare countries</a><span aria-current="page">Guinea-Bissau</span></nav>
<header><p class="eyebrow">Portuguese-speaking world · Africa</p><h1>Guinea-Bissau</h1><p class="sub">Explore the 2023 legislative results and 29 electoral constituencies. The 2025 election process was interrupted and official results were not released.</p></header>
<section class="panel world-panel" id="results"><h2>National Assembly · 4 June 2023</h2>
<p>The gazette names the five groups that elected members; the list is not a complete national vote table. The 102 seats describe the election allocation, not the current composition. This was a legislative election, not a direct presidential ballot.</p>
<p>Scroll the table sideways to see all columns.</p>
<div class="world-table" tabindex="0" role="region" aria-label="Guinea-Bissau elected groups"><table><caption>Gazette figures for elected groups</caption><thead><tr><th scope="col">Group</th><th scope="col">Votes</th><th scope="col">Printed share</th><th scope="col">Seats</th></tr></thead><tbody>{national}</tbody></table></div>
<p>The gazette reports {result['registered']:,} registered electors and {result['voters']:,} voters. Percentages are printed by the gazette; the five groups do not include every list.</p>
<p><a href="{escape(result['gazette'], quote=True)}">Archived official gazette</a> · <a href="{escape(result['transcription'], quote=True)}">Election.org transcription and source notes</a> · <a href="/world/gnb-2023.json">Download results JSON</a> · <a href="https://ang.gw/eleicoes-gerais-cne-declara-indisponibilidade-para-anunciar-resultados-eleitorais-provisorios-por-falta-de-atas-de-apuramento-regional/">2025 commission statement</a></p></section>
<section class="panel world-panel" id="constituencies"><h2>Explore constituencies</h2><p>These are the commission’s separate slide figures, not a breakdown of the gazette’s final total: the slides sum to 710,233 voters, 825 fewer than the gazette. Africa and Europe are overseas constituencies; the six Bissau constituencies retain their official numbers. Open a constituency to see all printed list votes and seats.</p>
<p>Constituency 11 has one unaccounted voter in its printed ballot categories; constituency 16’s list votes exceed its printed valid total by 100. Values are reproduced as reported.</p>{''.join(details)}</section>'''
    folder = Path(target) / 'world'
    folder.mkdir(exist_ok=True)
    (folder / 'gnb.html').write_text(page_shell('Guinea-Bissau · Election Atlas', 'Guinea-Bissau’s 2023 national and constituency legislative election results.', '/world/gnb', body, '<link rel="stylesheet" href="/world-v2.css">'), encoding='utf-8')
    (folder / 'gnb-2023.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def build_sao_tome(target: Path, page_shell: PageShell) -> None:
    result = json.loads((HERE / 'world' / 'sao-tome-2026.json').read_text(encoding='utf-8'))
    parties, districts, seat_parties = result['parties'], result['constituencies'], result['seat_parties']
    if (result['date'] != '2026-09-27' or len(parties) != 7 or len(districts) != 9 or
            len({p['name'] for p in parties}) != 7 or len({d['name'] for d in districts}) != 9 or
            any(type(result[k]) is not int or result[k] < 0 for k in ('registered', 'voters', 'abstention', 'blank', 'invalid', 'valid')) or
            result['voters'] + result['abstention'] != result['registered'] or
            result['valid'] + result['blank'] + result['invalid'] != result['voters'] or
            any(type(p['votes']) is not int or p['votes'] < 0 or type(p['seats']) is not int or p['seats'] < 0 for p in parties) or
            sum(p['votes'] for p in parties) != result['valid'] or sum(p['seats'] for p in parties) != 55 or
            len(seat_parties) != 4 or any(len(d['seats']) != 4 or any(type(n) is not int or n < 0 for n in d['seats']) for d in districts) or
            [sum(d['seats']) for d in districts] != [13, 10, 7, 5, 6, 7, 5, 1, 1] or
            any(sum(d['seats'][i] for d in districts) != next(p['seats'] for p in parties if p['name'] == name) for i, name in enumerate(seat_parties))):
        raise ValueError('São Tomé and Príncipe election totals do not reconcile')
    for key in ('source', 'source_context', 'alternate_transcription', 'seat_source', 'seat_confirmation', 'observation'):
        url = urlsplit(result[key])
        if url.scheme != 'https' or not url.netloc:
            raise ValueError('Invalid São Tomé and Príncipe source URL')
    national = ''.join(f'<tr><th scope="row">{escape(p["name"])}</th><td>{p["votes"]:,}</td><td>{100*p["votes"]/result["valid"]:.2f}%</td><td>{p["seats"]}</td></tr>' for p in parties)
    headers = ''.join(f'<th scope="col">{escape(name)}</th>' for name in seat_parties)
    seat_rows = ''.join(f'<tr><th scope="row">{escape(d["name"])}</th>' + ''.join(f'<td>{n}</td>' for n in d['seats']) + f'<td>{sum(d["seats"])}</td></tr>' for d in districts)
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/compare-countries">Compare countries</a><span aria-current="page">São Tomé and Príncipe</span></nav>
<header><p class="eyebrow">Portuguese-speaking world · Africa</p><h1>São Tomé and Príncipe</h1><p class="sub">Explore the 2026 legislative vote and reported constituency seats. Local vote totals and other years are not yet indexed.</p></header>
<section class="panel world-panel" id="results"><h2>National Assembly · 27 September 2026</h2>
<p>This was a legislative election, not a direct presidential ballot. No list won the 28 seats needed for an outright majority. Seats describe the election allocation, not necessarily current membership.</p>
<p>Scroll the table sideways to see all columns.</p><div class="world-table" tabindex="0" role="region" aria-label="São Tomé and Príncipe national results"><table><caption>Court vote counts and seats reported by local press</caption><thead><tr><th scope="col">List</th><th scope="col">Votes</th><th scope="col">Calculated share</th><th scope="col">Seats</th></tr></thead><tbody>{national}</tbody></table></div>
<p>The court reports {result['registered']:,} registered electors, {result['voters']:,} voters, {result['blank']:,} blank and {result['invalid']:,} invalid votes. The seven lists sum to {result['valid']:,} valid votes. Shares above are calculated from those votes: the handwritten percentages on the court notice do not reconcile with its counts.</p>
<p>The notice records 4,224 votes for MCI/PS-PUN; <a href="{escape(result['alternate_transcription'], quote=True)}">another published transcription</a> reports 4,222. We follow the court image, whose seven list counts reconcile exactly with its ballot categories. The notice does not list seats; the seat figures come from local reporting of the court announcement and reconcile to 55.</p>
<p><a href="{escape(result['source'], quote=True)}">Court’s signed national notice</a> · <a href="{escape(result['source_context'], quote=True)}">Global Election Index source notes</a> · <a href="{escape(result['seat_source'], quote=True)}">Vitrina: reported seat allocation</a> · <a href="{escape(result['observation'], quote=True)}">EU observation statement</a> · <a href="/world/stp-2026.json">Download result JSON</a></p></section>
<section class="panel world-panel" id="constituencies"><h2>Reported seats by constituency</h2><p>These are seats, not local vote totals. Vitrina reports the court announcement by constituency; the court image linked above contains only national votes. Europe and Africa are overseas constituencies. A party representative sought a recount in Mé-Zóchi; see the reporting for context.</p>
<p>Scroll the table sideways to see all columns.</p><div class="world-table" tabindex="0" role="region" aria-label="São Tomé and Príncipe constituency seat allocations"><table><caption>Seats by constituency and list, as reported by Vitrina</caption><thead><tr><th scope="col">Constituency</th>{headers}<th scope="col">Total</th></tr></thead><tbody>{seat_rows}</tbody></table></div></section>'''
    folder = Path(target) / 'world'
    folder.mkdir(exist_ok=True)
    (folder / 'stp.html').write_text(page_shell('São Tomé and Príncipe · Election Atlas', 'São Tomé and Príncipe’s 2026 national legislative votes and reported constituency seats.', '/world/stp', body, '<link rel="stylesheet" href="/world-v2.css">'), encoding='utf-8')
    (folder / 'stp-2026.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def build_equatorial_guinea(target: Path, page_shell: PageShell) -> None:
    result = json.loads((HERE / 'world' / 'equatorial-guinea-2022.json').read_text(encoding='utf-8'))
    combined, general, diplomatic = (result[k] for k in ('combined', 'government_summary', 'diplomatic'))
    candidates, seats = result['candidates'], result['seat_results']
    if (result['date'] != '2022-11-20' or len(candidates) != 3 or len({c['name'] for c in candidates}) != 3 or
            any(type(c['votes']) is not int or c['votes'] < 0 for c in candidates) or
            any(type(row[k]) is not int or row[k] < 0 for row in (combined, general, diplomatic) for k in ('registered', 'voters', 'valid')) or
            any(type(row[k]) is not int or row[k] < 0 for row, keys in ((combined, ('invalid_reported',)), (general, ('invalid', 'blank')), (diplomatic, ('invalid', 'blank'))) for k in keys) or
            len(diplomatic['candidate_votes']) != len(candidates) or
            any(type(n) is not int or n < 0 for n in diplomatic['candidate_votes']) or
            combined['valid'] != sum(c['votes'] for c in candidates) or
            combined['valid'] + combined['invalid_reported'] != combined['voters'] or
            general['valid'] + general['blank'] + general['invalid'] != general['voters'] or
            diplomatic['valid'] + diplomatic['blank'] + diplomatic['invalid'] != diplomatic['voters'] or
            general['registered'] + diplomatic['registered'] != combined['registered'] or
            general['voters'] + diplomatic['voters'] != combined['voters'] - 2 or
            general['valid'] + diplomatic['valid'] != combined['valid'] - 2 or
            sum(diplomatic['candidate_votes']) != diplomatic['valid'] + 20 or
            any(row['voters'] > row['registered'] for row in (combined, general, diplomatic)) or
            [s['elected'] for s in seats] != [100, 55, 588] or
            any(s['elected'] != s['pdge_allies'] for s in seats)):
        raise ValueError('Equatorial Guinea figures do not reconcile with documented source differences')
    for key in ('government_source', 'au_source', 'context_source'):
        url = urlsplit(result[key])
        if url.scheme != 'https' or not url.netloc:
            raise ValueError('Invalid Equatorial Guinea source URL')
    rows = ''.join(f'<tr><th scope="row">{escape(c["name"])}</th><td>{c["votes"]:,}</td><td>{100*c["votes"]/combined["valid"]:.2f}%</td><td>{escape(c["party"])}</td></tr>' for c in candidates)
    accounting = ''.join(f'<tr><th scope="row">{escape(label)}</th><td>{row["registered"]:,}</td><td>{row["voters"]:,}</td><td>{row["valid"]:,}</td></tr>' for label, row in [('African Union combined', combined), ('Government general summary; scope unclear', general), ('Government diplomatic missions', diplomatic)])
    seat_rows = ''.join(f'<tr><th scope="row">{escape(s["office"])}</th><td>{s["elected"]:,}</td><td>{s["pdge_allies"]:,}</td></tr>' for s in seats)
    body = f'''<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/compare-countries">Compare countries</a><span aria-current="page">Equatorial Guinea</span></nav>
<header><p class="eyebrow">Spanish- and Portuguese-speaking world · Africa</p><h1>Equatorial Guinea</h1><p class="sub">Explore the 2022 national election results and the differences between published ballot summaries. Reconciled local returns are not yet indexed.</p></header>
<section class="panel world-panel" id="results"><h2>Presidential election · 20 November 2022</h2>
<p>The electoral board declared Obiang elected. A UN report records that the CPDS candidate alleged fraud, irregularities and forced public voting; the ruling party rejected those allegations. Published vote totals alone do not establish election fairness.</p>
<p>Scroll the table sideways to see all columns.</p><div class="world-table" tabindex="0" role="region" aria-label="Equatorial Guinea presidential results"><table><caption>Candidate votes as reported by the electoral board and African Union</caption><thead><tr><th scope="col">Candidate</th><th scope="col">Votes</th><th scope="col">Calculated share</th><th scope="col">Party</th></tr></thead><tbody>{rows}</tbody></table></div>
<p>The three candidates sum to {combined['valid']:,} valid votes in the African Union table. Shares are calculated from that denominator. The government separately stated 94.9% for Obiang, which does not reconcile with these candidate totals.</p>
<p><a href="{escape(result['government_source'], quote=True)}">Government publication of the electoral board’s announcement</a> · <a href="{escape(result['au_source'], quote=True)}">African Union results table</a> · <a href="{escape(result['context_source'], quote=True)}">UN report on the election</a> · <a href="/world/gnq-2022.json">Download result JSON</a></p></section>
<section class="panel world-panel" id="accounting"><h2>Published ballot summaries</h2><p>The government does not specify the geographic scope of its general summary. Adding that summary to its diplomatic figures gives two fewer voters and valid votes than the African Union combined table; its diplomatic candidate figures exceed its diplomatic valid total by 20. These are separate reported figures, not a reconciled geographic breakdown.</p>
<p>Scroll the table sideways to see all columns.</p><div class="world-table" tabindex="0" role="region" aria-label="Equatorial Guinea ballot accounting"><table><caption>Ballot totals by source and stated scope</caption><thead><tr><th scope="col">Source</th><th scope="col">Registered</th><th scope="col">Voters</th><th scope="col">Valid</th></tr></thead><tbody>{accounting}</tbody></table></div></section>
<section class="panel world-panel" id="seats"><h2>Other offices elected that day</h2><p>The electoral board also reported the following elected seats for PDGE and its allies. The Senate includes additional appointed members; these are election allocations, not current membership. Local seat allocations are not indexed.</p><div class="world-table" tabindex="0" role="region" aria-label="Equatorial Guinea elected seats"><table><caption>Election seats reported by the electoral board</caption><thead><tr><th scope="col">Office</th><th scope="col">Elected seats</th><th scope="col">PDGE and allies</th></tr></thead><tbody>{seat_rows}</tbody></table></div></section>'''
    folder = Path(target) / 'world'
    folder.mkdir(exist_ok=True)
    (folder / 'gnq.html').write_text(page_shell('Equatorial Guinea · Election Atlas', 'Equatorial Guinea’s 2022 national election results and published ballot accounting.', '/world/gnq', body, '<link rel="stylesheet" href="/world-v2.css">'), encoding='utf-8')
    (folder / 'gnq-2022.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
