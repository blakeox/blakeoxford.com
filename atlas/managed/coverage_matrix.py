"""Build a coverage ledger from actual published Atlas routes and registries."""
import json
from html import escape
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = '<link rel="stylesheet" href="/coverage-v1.css">'

# Brazil and Portugal are already listed above; this is the rest of the CPLP.
# A place is not marked indexed until its generated profile exists.
OTHER_CPLP = (
    ('AGO', 'Angola', 'ago', 'ago-2022.json', 'National votes and seats; local returns not indexed'),
    ('CPV', 'Cabo Verde', 'cpv', 'cpv-2026.json', 'National votes and seats; constituency seats and reported votes'),
    ('GNQ', 'Equatorial Guinea', 'gnq', 'gnq-2022.json', '2022 presidential totals and national elected seats; geographic totals do not reconcile'),
    ('GNB', 'Guinea-Bissau', 'gnb', 'gnb-2023.json', '2023 elected groups; 29 constituency vote and seat tables'),
    ('MOZ', 'Mozambique', 'moz', 'moz-2024.json', 'National presidential votes; Assembly constituency seats'),
    ('STP', 'São Tomé and Príncipe', 'stp', 'stp-2026.json', '2026 national votes; constituency seats reported by local press'),
    ('TLS', 'Timor-Leste', 'tls', 'tls-2023.json', '2023 parliamentary totals; 2022 presidential rounds and runoff areas'),
)


# Labels describe indexed geographic returns, not complete country coverage.
WORLD_LOCAL = {
    'CPV': 'Constituency seats',
    'GNB': 'Constituency votes and seats',
    'MOZ': 'Constituency seats',
    'STP': 'Reported constituency seats',
}

LOCAL_RESULTS = {
    'ARG': [('2023 presidential results by province', '/argentina'), ('2023 voting circuits', '/local')],
    'BLZ': [('Municipal elections', '/countries/blz/municipal')],
    'BRA': [('State governor elections', '/countries/bra/governors')],
    'CHL': [('Presidential first rounds by region', '/countries/chl/first-rounds'), ('Presidential runoffs by commune', '/countries/chl/runoffs'), ('Regional governor elections', '/countries/chl/governors')],
    'CUB': [('Municipal participation', '/countries/cub/municipal')],
    'CRI': [('2026 presidential votes by province, canton and district', '/countries/cri/presidential-2026'), ('2022 first-round votes by province, canton and district', '/countries/cri/presidential-2022')],
    'BOL': [('2025 presidential runoff departments and overseas', '/countries/bol/runoff-2025')],
    'GTM': [('2023 preliminary presidential votes by area', '/countries/gtm/departments')],
    'HTI': [('2016 preliminary presidential votes by department', '/countries/hti/departments')],
    'GUY': [('Regional council elections', '/countries/guy/regional-councils')],
    'MEX': [('Federal-entity comparison', '/compare/mex')],
    'NIC': [('Caribbean regional councils', '/countries/nic/caribbean-councils')],
    'PAN': [('2024 presidential votes by area and circuit', '/countries/pan/presidential-2024')],
    'PER': [('2026 presidential votes by area, both rounds', '/countries/per/presidential-2026'), ('Regional governor elections', '/countries/per/governors')],
    'PRY': [('Departmental elections', '/countries/pry/departments')],
    'SLV': [('Municipal elections', '/countries/slv/municipal')],
    'URY': [('Departmental elections', '/countries/ury/departments')],
}



def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def build_coverage(target, overlay, page_shell):
    votes = read(overlay / 'regional-votes.json')
    registered = read(HERE / 'history' / 'congress.json')
    rows = []
    for code, country in votes.items():
        slug = code.lower()
        timeline = read(target / 'timelines' / f'{slug}.json')
        annotated = sorted({event['type'] for event in timeline['events']
                            if event['type'] in timeline.get('coverage_categories', {})})
        seats = timeline.get('congress_seat_results', [])
        compare_file = target / 'compare' / f'{slug}.json'
        comparison = read(compare_file) if compare_file.is_file() else {}
        compare_path = '/compare' if code == 'ARG' else f'/compare/{slug}'
        if code in {'ARG', 'MEX'}:
            compare_status = 'available'
            compare_note = 'District comparison' if code == 'ARG' else 'Federal-entity comparison'
        elif comparison.get('status') == 'available':
            compare_status = 'available'
            compare_note = 'National comparison'
        elif comparison.get('status') == 'not_comparable':
            compare_status = 'not_comparable'
            compare_note = ('Legislative comparison' if comparison.get('legislative_comparison_href') else 'No comparable pair')
        else:
            compare_status = 'not_indexed'
            compare_note = 'Not indexed'
            compare_path = None
        local = []
        for label, path in LOCAL_RESULTS.get(code, []):
            if (target / (path.lstrip('/') + '.html')).is_file():
                local.append({'label': label, 'url': path})
        if country.get('leg'):
            local.append({'label': 'Archived legislative constituencies', 'url': f'/countries/{slug}#districts'})
        rows.append({
            'code': code, 'name': country['name'], 'region': country['region'],
            'profile': f'/countries/{slug}', 'timeline': f'/timelines/{slug}',
            'congress': timeline['congress_href'], 'compare': compare_path,
            'local_results': local,
            'comparison_status': compare_status, 'comparison_label': compare_note,
            'legislative_comparison_href': comparison.get('legislative_comparison_href'),
            'sourced_congressional_dates': len({event['date'] for event in registered.get(code, {}).get('contests', [])}
                | {event['date'] for event in timeline['events'] if event['type'] == 'assembly_ballot' and event.get('seats_at_stake')}),
            'party_seat_tables': len(seats),
            'party_seat_coverage_note': timeline.get('congress_seat_coverage_note'),
            'provisional_party_seat_tables': sum(r['result_status'] == 'official_provisional' for r in seats),
            'historical_annotations': annotated,
        })
    rows.sort(key=lambda row: (row['region'], row['name']))
    peers = []
    for slug in ('esp', 'prt'):
        record = read(target / 'iberia' / f'{slug}.json')
        compare = f'/iberia/{slug}/compare' if (target / 'iberia' / slug / 'compare.html').is_file() else None
        local_path = f'/iberia/{slug}/constituencies'
        peers.append({'code': record['iso3'], 'name': record['name'], 'profile': f'/iberia/{slug}',
                      'compare': compare, 'local_results': local_path if (target / (local_path.lstrip('/') + '.html')).is_file() else None, 'selected_elections': len(record['elections']),
                      'included_in_latin_america_totals': False})
    wider = []
    for code, name, slug, filename, detail in OTHER_CPLP:
        profile_file = target / 'world' / f'{slug}.html' if slug else None
        result_file = target / 'world' / filename if filename else None
        available = bool(profile_file and profile_file.is_file() and result_file.is_file())
        record = read(result_file) if available else None
        local = None
        if available and code in WORLD_LOCAL and 'id="constituencies"' in profile_file.read_text(encoding='utf-8'):
            local = {'label': WORLD_LOCAL[code], 'url': f'/world/{slug}#constituencies'}
        wider.append({'code': code, 'name': name,
                      'status': 'available' if available else 'not_indexed',
                      'profile': f'/world/{slug}' if available else None,
                      'election_date': record['date'] if record else None,
                      'coverage': detail if available else None, 'local_results': local,
                      'additional_local_results': ([{'label': 'Presidential votes by constituency', 'url': '/world/cpv/presidential'}] if code == 'CPV' and (target / 'world/cpv/presidential.html').is_file() else [{'label': '2022 presidential runoff areas', 'url': '/world/tls/presidential'}] if code == 'TLS' and (target / 'world/tls/presidential.html').is_file() else []),
                      'included_in_latin_america_totals': False})
    output = {'latin_america_count': len(rows), 'latin_america': rows, 'iberian_peers': peers,
              'other_cplp_members': wider}

    (target / 'coverage.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (target / 'coverage-v1.css').write_text((HERE / 'coverage-v1.css').read_text(), encoding='utf-8')

    def row_html(row):
        def link(url, title):
            return f'<a href="{escape(url, quote=True)}">{escape(title)}</a>' if url else escape(title)
        congress = row['sourced_congressional_dates']
        seat_tables = row['party_seat_tables']
        provisional = row['provisional_party_seat_tables']
        count = f'{congress} sourced' if congress else 'Archive only or no returns'
        seats_label = (f'{seat_tables} indexed' + (f', {provisional} provisional' if provisional else '')
                       if seat_tables else 'Not indexed')
        local = '<br>'.join(link(item['url'], item['label']) for item in row['local_results']) or 'Not indexed'
        annotations = len(row['historical_annotations'])
        history = f'{annotations} documented type' + ('s' if annotations != 1 else '') if annotations else 'Timeline'
        return (f'<tr><th scope="row">{link(row["profile"], row["name"])}</th>'
                f'<td>{escape(row["region"])}</td><td>{link(row["legislative_comparison_href"] or row["compare"], row["comparison_label"])}</td>'
                f'<td>{local}</td><td>{link(row["congress"], count)}</td><td>{link(row["congress"], seats_label)}</td>'
                f'<td>{link(row["timeline"], history)}</td></tr>')

    def mobile_card(row):
        def anchor(url, text):
            return f'<a href="{escape(url, quote=True)}">{escape(text)}</a>' if url else escape(text)
        comparison = row['legislative_comparison_href'] or row['compare']
        local = ''.join(f'<li>{anchor(item["url"], item["label"])}</li>' for item in row['local_results'])
        local_html = f'<ul>{local}</ul>' if local else '<p>Not indexed</p>'
        dates = row['sourced_congressional_dates']
        date_label = f'{dates} sourced' if dates else 'Archive only or no returns'
        seats = row['party_seat_tables']
        provisional = row['provisional_party_seat_tables']
        seats_label = (f'{seats} indexed' + (f', {provisional} provisional' if provisional else '')
                       if seats else 'Not indexed')
        annotations = len(row['historical_annotations'])
        history_label = f'{annotations} documented type' + ('s' if annotations != 1 else '') if annotations else 'Timeline'
        return (f'<li><details><summary><strong>{escape(row["name"])}</strong>'
                f'<span>{escape(row["region"])} · {escape(row["comparison_label"])}</span></summary>'
                f'<div><p>{anchor(row["profile"], "Country profile")} · {anchor(comparison, row["comparison_label"])}</p>'
                f'<h3>Local results</h3>{local_html}'
                f'<p>Congressional dates: {anchor(row["congress"], date_label)}<br>'
                f'Party seat tables: {anchor(row["congress"], seats_label)}<br>'
                f'History: {anchor(row["timeline"], history_label)}</p>'
                '</div></details></li>')

    peer_links = ''.join(f'<li><a href="{p["profile"]}">{escape(p["name"])}</a>'
                         + (f' · <a href="{p["compare"]}">Compare elections</a>' if p['compare'] else '')
                         + (f' · <a href="{p["local_results"]}">Constituency results</a>' if p['local_results'] else '')
                         + '</li>' for p in peers)
    wider_items = ''.join(
        f'<li><strong><a href="{escape(row["profile"], quote=True)}">{escape(row["name"])}</a></strong>'
        f' <span>· {escape(row["election_date"])} · {escape(row["coverage"])}</span>'
        + (f' · <a href="{escape(row["local_results"]["url"], quote=True)}">{escape(row["local_results"]["label"])}</a>' if row['local_results'] else '') + ''.join(f' · <a href="{escape(item["url"], quote=True)}">{escape(item["label"])}</a>' for item in row['additional_local_results']) + '</li>'
        if row['profile'] else f'<li><strong>{escape(row["name"])}</strong> <span>· Not indexed</span></li>'
        for row in wider)
    body = f'''<header><p class="eyebrow">Latin America Election Atlas</p><h1>Election coverage by country</h1>
<p class="sub">See what can be compared, where congressional results are sourced, and which historical gaps are documented.</p></header>
<section class="panel atlas-coverage"><h2>Latin America · {len(rows)} countries</h2>
<p>“Not indexed” describes this Atlas, not whether an election took place. National comparison pages are not a claim of comparable local boundaries. A sourced election date does not necessarily include a party seat table.</p>
<p class="atlas-coverage-mobile-intro">Choose a country to see its available comparisons, local results and history.</p>
<ul class="atlas-coverage-cards">{''.join(map(mobile_card, rows))}</ul>
<div class="atlas-coverage-scroll" tabindex="0" role="region" aria-label="Country coverage table">
<table><caption>Indexed datasets and coverage by country</caption><thead><tr>
<th scope="col">Country</th><th scope="col">Region</th><th scope="col">Compare</th>
<th scope="col">Local results</th><th scope="col">National congressional dates</th><th scope="col">Party seat tables</th><th scope="col">History</th>
</tr></thead><tbody>{''.join(map(row_html, rows))}</tbody></table></div></section>
<section class="panel atlas-coverage"><h2>Iberian peers</h2><p>Spain and Portugal are separate from Latin American coverage totals.</p><ul>{peer_links}</ul></section>
<section class="panel atlas-coverage"><h2>Other Portuguese-speaking community members</h2>
<p>The <a href="https://www.cplp.org/estados-membros/">CPLP</a> has nine member states. Brazil and Portugal appear in the sections above; Equatorial Guinea is also Spanish-speaking. An indexed profile does not imply complete historical or geographic coverage.</p>
<ul>{wider_items}</ul></section>
<p><a href="/coverage.json">Download the coverage ledger JSON</a></p>'''
    (target / 'coverage.html').write_text(page_shell(
        'Election coverage by country · Election Atlas',
        'See country comparisons, national congressional coverage, and documented history in the Election Atlas.',
        '/coverage', body, ASSETS), encoding='utf-8')
