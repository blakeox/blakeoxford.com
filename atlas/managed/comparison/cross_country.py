"""Build a source-linked cross-country view from the reconciled comparison data."""
import json
from html import escape
from pathlib import Path

from comparison.legislative_cards import legislative_summaries
from history.seat_results import SEAT_GAPS
from comparison.regional import PPEG, UNAVAILABLE, ballot, bolivia_2025_ballots, brazil_2026_ballots, chile_ballots, ecuador_first_rounds, guatemala_2023_ballots, honduras_2025_ballot, iso_day, paraguay_2023_ballot, panama_2024_ballot, peru_2026_ballots, structure_comparison, uruguay_2024_ballot
from countries import SOURCES, href_map, pres_key, valid_url
from presidential_results import load_results
from timor_presidential import load_tl_presidential

OFFICIAL_SOURCES = {'Argentina CNE', 'Haiti CEP, final tally', 'Mexico INE',
                    'Dominican Republic JCE', 'Costa Rica TSE, definitive scrutiny'}


def comparison_rows(votes):
    rows = []
    for code, country in votes.items():
        data = structure_comparison(code, country)
        # A cross-country comparison needs one election, not a historical
        # pair. Use the latest indexed first round only when its source and
        # denominator pass the same validation as the national series.
        records = [item for item in country['pres'] if item.get('first') and iso_day(item.get('date'))]
        record = max(records, key=lambda item: item['date'], default=None)
        if record and sum(item['date'] == record['date'] for item in records) != 1:
            record = None
        if record and code == 'BOL' and record['date'] == '2019-10-20':
            record = None  # Annulled under Law 1266, as in the national series.
        latest = None
        if code == 'PER' and (not records or max(item['date'] for item in records) <= '2026-04-12'):
            latest = peru_2026_ballots()[0]
        elif code == 'HND' and (not records or max(item['date'] for item in records) <= '2025-11-30'):
            latest = honduras_2025_ballot()
        elif code == 'CHL' and (not records or max(item['date'] for item in records) <= '2025-11-16'):
            latest = chile_ballots()[0][-1]
        elif code == 'ECU' and (not records or max(item['date'] for item in records) <= '2025-02-09'):
            latest = ecuador_first_rounds()[-1]
        elif record and code == 'BOL' and record['date'] == '2025-08-17':
            latest = bolivia_2025_ballots()[0]
        elif record and code == 'PAN' and record['date'] == '2024-05-05':
            latest = panama_2024_ballot()
        elif code == 'BRA' and (not records or max(item['date'] for item in records) <= '2026-10-04'):
            latest = brazil_2026_ballots()[0]
        elif record and code == 'URY' and record['date'] == '2024-10-27':
            latest = uruguay_2024_ballot()
        elif record and code == 'GTM' and record['date'] == '2023-06-25':
            latest = guatemala_2023_ballots()[0]
        elif record and code == 'PRY' and record['date'] == '2023-04-30':
            latest = paraguay_2023_ballot()
        elif record:
            label = record.get('src')
            url = (PPEG if label == 'PPEG' else
                   (valid_url(record.get('url')) or valid_url(SOURCES.get(label)))
                   if label in OFFICIAL_SOURCES else None)
            if url:
                latest = ballot(code, record['date'], 'first', record['first'], label, url,
                                'research_archive' if label == 'PPEG' else 'election_authority',
                                href_map(code, 'pres', pres_key(record), '#details'))
        rows.append({'code': code, 'name': country['name'], 'region': country['region'],
                     'profile': f'/countries/{code.lower()}',
                     'comparison': '/compare' if code == 'ARG' else f'/compare/{code.lower()}',
                     'ballot': latest,
                     'note': ' '.join(dict.fromkeys(filter(None, (
                         ('Brazil 2026 covers both national presidential rounds; this card compares first rounds only.'
                          if code == 'BRA' and latest and latest['date'] == '2026-10-04' else data['note']), record.get('note') if latest and record and latest['date'] == record['date'] else None)))),
                     'reason': UNAVAILABLE.get(code) if code != 'HTI' else None})
    return sorted(rows, key=lambda row: row['name'])


def comparison_metrics(row):
    """Expose only like-labelled election snapshots; source details stay on each card."""
    ballot = row['ballot']
    legislature = row.get('legislature')
    if ballot:
        lead, second = ballot['candidates'][:2]
        date_label = ballot['date'] + (f" · {ballot['count_status']}" if ballot.get('count_status') else '')
        presidential = [date_label, lead['candidate'], f"{lead['share_pct']:.2f}%",
                        f"{lead['share_pct'] - second['share_pct']:.2f} percentage points",
                        f"{ballot['candidate_vote_denominator']:,}"]
    else:
        presidential = ['Not comparable in this view'] * 5
    if legislature:
        chamber = f"{legislature['chamber']} · {legislature['date']}"
        full = (f"; {legislature['chamber_size']:,} in full chamber"
                if legislature['contested'] != legislature['chamber_size'] else '')
        legislative = [chamber, ' / '.join(legislature['leaders']),
                       f"{legislature['leader_seats']:,} of {legislature['contested']:,} seats contested{full}",
                       legislature['status']]
    else:
        legislative = ['Not indexed'] * 4
    return presidential + legislative


def render_card(row):
    name = escape(row['name'])
    profile = escape(row['profile'], quote=True)
    comparison = escape(row['comparison'], quote=True)
    ballot = row['ballot']
    if ballot:
        leader, second = ballot['candidates'][:2]
        margin = leader['share_pct'] - second['share_pct']
        source = ballot['source']
        source_link = f'<a href="{escape(source["url"], quote=True)}">{escape(source["label"])}</a>'
        supporting_links = ''.join(
            f' · <a href="{escape(item["url"], quote=True)}">{escape(item["label"])}</a>'
            for item in ballot.get('additional_sources', ())
        )
        status = f'<p>{escape(ballot["count_status"])}</p>' if ballot.get('count_status') else ''
        detail = (f'<h3>Presidential election</h3><p><time datetime="{ballot["date"]}">{ballot["date"]}</time> · First or only round</p>{status}'
                  f'<p><strong>{escape(leader["candidate"])}</strong> · {leader["share_pct"]:.2f}%</p>'
                  f'<p>Lead over second: {margin:.2f} percentage points</p>'
                  f'<p>Votes in denominator: {ballot["candidate_vote_denominator"]:,}</p>'
                  f'<p>Sources: {source_link}{supporting_links}</p>')
    else:
        detail = '<p>No comparable presidential first-round result is available in this view.</p>'
        if row['reason']:
            detail += f'<p>{escape(row["reason"])}</p>'
    if row.get('presidential_href'):
        detail += f'<p><a href="{escape(row["presidential_href"], quote=True)}">Explore presidential results</a></p>'
    if row['note']:
        detail += f'<p>{escape(row["note"])}</p>'
    legislature = row.get('legislature')
    if legislature:
        leaders = ' / '.join(escape(name) for name in legislature['leaders'])
        partial = (f' ({legislature["chamber_size"]:,} seats in full chamber)' if legislature['contested'] != legislature['chamber_size'] else '')
        source_url = escape(legislature['source_url'], quote=True)
        detail += (f'<section class="cc-legislature" aria-label="Legislative election">'
                   f'<h3>Legislative election</h3><p>{escape(legislature["chamber"])} · '
                   f'<time datetime="{escape(legislature["date"], quote=True)}">{escape(legislature["date"])}</time></p>'
                   f'<p>{"Largest groups (tied)" if len(legislature["leaders"]) > 1 else "Largest group"}: {leaders} · <strong>{legislature["leader_seats"]:,} of {legislature["contested"]:,} seats contested</strong>{partial}</p>'
                   f'<p>{escape(legislature["status"])} · <a href="{source_url}">{escape(legislature["source"])}</a></p>'
                   + (f'<p>{escape(legislature["note"])}</p>' if legislature['note'] else '') + '</section>')
    else:
        gap = escape(SEAT_GAPS.get(row['code'], 'A complete legislative seat allocation is not indexed.'))
        detail += f'<section class="cc-legislature" aria-label="Legislative election"><h3>Legislative election</h3><p>{gap}</p></section>'
    local = row.get('local_results', [])
    if local:
        links = ''.join(f'<li><a href="{escape(item["url"], quote=True)}">{escape(item["label"])}</a></li>' for item in local)
        local_html = f'<section class="cc-local" aria-label="Local results"><h3>Local results</h3><ul>{links}</ul></section>'
    else:
        local_html = '<section class="cc-local" aria-label="Local results"><h3>Local results</h3><p>No local results indexed in the coverage ledger.</p></section>'
    comparison_label = escape(row.get('comparison_label', f'Explore {row["name"]} comparisons'))
    comparison_link = '' if any(item['url'] == row['comparison'] for item in local) else f'<a href="{comparison}">{comparison_label}</a> · '
    metrics = escape(json.dumps(comparison_metrics(row), ensure_ascii=False), quote=True)
    return (f'<li class="panel cc-card" data-country="{escape(row["code"], quote=True)}" data-metrics="{metrics}"><h2><a href="{profile}">{name}</a></h2>'
            f'<p class="cc-region">{escape(row["region"])}</p>{detail}{local_html}'
            f'<p>{comparison_link}'
            f'<a href="{profile}">Country profile and available detail</a></p></li>')


def build_cross_country(target, page_shell):
    target = Path(target)
    votes = json.loads((target / 'regional-votes.json').read_text(encoding='utf-8'))
    rows = comparison_rows(votes)
    moz = json.loads((target / 'world' / 'moz-2024.json').read_text(encoding='utf-8'))
    moz_ballot = ballot('MOZ', moz['date'], 'first',
                        [[c['name'], '', c['reported_share'], c['votes']] for c in moz['candidates']],
                        'Constitutional Council', moz['source'], 'election_authority', '/world/moz#results')
    if not moz_ballot:
        raise ValueError('Mozambique presidential comparison does not reconcile')
    gnq = json.loads((target / 'world' / 'gnq-2022.json').read_text(encoding='utf-8'))
    gnq_ballot = ballot('GNQ', gnq['date'], 'first',
                        [[c['name'], c['party'], round(100*c['votes']/gnq['combined']['valid'], 2), c['votes']] for c in gnq['candidates']],
                        'National electoral board, via African Union', gnq['au_source'], 'official_report', '/world/gnq#results',
                        extra_sources=({'label': 'Government publication of board announcement', 'url': gnq['government_source']},))
    if not gnq_ballot:
        raise ValueError('Equatorial Guinea presidential comparison does not reconcile')
    cv, pt = load_results()
    tl = load_tl_presidential()
    tl_first = tl['first']
    tl_ballot = ballot('TLS', tl_first['date'], 'first', [[name, '', round(100 * votes / tl_first['valid'], 3), votes] for name, votes in tl_first['candidates']], 'Court of Appeal', tl_first['source'], 'official_proclamation', '/world/tls/presidential')
    if not tl_ballot:
        raise ValueError('Timor-Leste presidential comparison does not reconcile')
    def official_ballot(code, date, names, votes, valid, source, route):
        rows = [(name, '', round(100 * n / valid, 3), n) for name, n in zip(names, votes, strict=True)]
        result = ballot(code, date, 'first', rows, 'National Electoral Commission', source, 'official_proclamation', route)
        if not result:
            raise ValueError(f'{code} presidential comparison does not reconcile')
        return result
    cv_ballot = official_ballot('CPV', cv['date'], cv['candidates'], cv['national']['votes'], cv['national']['valid'], cv['source'], '/world/cpv/presidential')
    first = pt['rounds'][0]
    pt_ballot = official_ballot('PRT', first['date'], [c[0] for c in first['candidates']], [c[1] for c in first['candidates']], first['valid'], first['source'], '/iberia/prt/presidential')
    rows += [
        {'code': 'MOZ', 'name': 'Mozambique', 'region': 'Africa', 'profile': '/world/moz',
         'comparison': '/world/moz#constituencies', 'comparison_label': 'Explore Mozambique’s constituency seats',
         'ballot': moz_ballot, 'note': 'Court-validated result was contested; see the profile for election observation context.', 'reason': None},
        {'code': 'GNQ', 'name': 'Equatorial Guinea', 'region': 'Africa', 'profile': '/world/gnq',
         'comparison': '/world/gnq#accounting', 'comparison_label': 'Explore Equatorial Guinea’s source totals',
         'ballot': gnq_ballot, 'note': 'The government published a conflicting percentage; the election was contested. See the profile for context.', 'reason': None},
        {'code': 'STP', 'name': 'São Tomé and Príncipe', 'region': 'Africa', 'profile': '/world/stp',
         'comparison': '/world/stp#constituencies', 'comparison_label': 'Explore São Tomé and Príncipe’s constituency seats',
         'ballot': None, 'note': None,
         'reason': 'São Tomé and Príncipe’s 2026 legislative election was not a presidential ballot.'},
        {'code': 'GNB', 'name': 'Guinea-Bissau', 'region': 'Africa', 'profile': '/world/gnb',
         'comparison': '/world/gnb#constituencies', 'comparison_label': 'Explore Guinea-Bissau’s constituencies',
         'ballot': None, 'note': None,
         'reason': 'Guinea-Bissau’s 2023 legislative election was not a presidential ballot.'},
        {'code': 'AGO', 'name': 'Angola', 'region': 'Africa', 'profile': '/world/ago',
         'comparison': '/world/ago#results', 'comparison_label': 'Explore Angola’s 2022 result',
         'ballot': None, 'note': None,
         'reason': 'Angola’s 2022 general election used party lists; it was not a separate presidential ballot.'},
        {'code': 'CPV', 'name': 'Cabo Verde', 'region': 'Africa', 'profile': '/world/cpv',
         'comparison': '/world/cpv#constituencies', 'comparison_label': 'Explore Cabo Verde’s constituency seats', 'presidential_href': '/world/cpv/presidential',
         'ballot': cv_ballot, 'note': 'Cabo Verde’s presidential and legislative elections are separate; the gazette reports a one-ballot accounting difference in Santiago Sul. A challenge was rejected as premature; see the presidential results for context.',
         'reason': None},
        {'code': 'TLS', 'name': 'Timor-Leste', 'region': 'Southeast Asia', 'profile': '/world/tls',
         'comparison': '/world/tls#results', 'comparison_label': 'Explore Timor-Leste’s 2023 result',
         'presidential_href': '/world/tls/presidential', 'ballot': tl_ballot,
         'note': 'The 2022 presidential runoff and 2023 parliamentary election are separate; explore the results for both rounds and runoff areas.', 'reason': None},
        {'code': 'ESP', 'name': 'Spain', 'region': 'Iberia', 'profile': '/iberia/esp',
         'comparison': '/iberia/esp/compare', 'ballot': None, 'note': None,
         'reason': 'Spain elects a parliament; its legislative results are not a direct presidential ballot.'},
        {'code': 'PRT', 'name': 'Portugal', 'region': 'Iberia', 'profile': '/iberia/prt',
         'comparison': '/iberia/prt/compare', 'presidential_href': '/iberia/prt/presidential', 'ballot': pt_ballot, 'note': 'Portugal’s presidential election includes a later runoff; its parliamentary election is separate.',
         'reason': None},
    ]
    coverage = json.loads((target / 'coverage.json').read_text(encoding='utf-8'))
    local_by_country = {entry['code']: entry['local_results'] for entry in coverage['latin_america']}
    for entry in coverage['other_cplp_members']:
        local_by_country[entry['code']] = ([entry['local_results']] if entry['local_results'] else []) + entry.get('additional_local_results', [])
    for entry in coverage['iberian_peers']:
        local_by_country[entry['code']] = ([{'label': '2023 constituency seats' if entry['code'] == 'ESP' else '2024 and 2025 constituency results', 'url': entry['local_results']}]
                                           if entry['local_results'] else [])
    legislatures = legislative_summaries(target)
    for row in rows:
        row['legislature'] = legislatures.get(row['code'])
        row['local_results'] = local_by_country.get(row['code'], [])
    rows.sort(key=lambda row: row['name'])
    cards = ''.join(render_card(row) for row in rows)
    options = ''.join(f'<option value="{escape(row["code"], quote=True)}">{escape(row["name"])}</option>' for row in rows)
    body = f'''<header><p class="eyebrow">Latin America and beyond · Election records</p>
<h1>Compare countries</h1>
<p class="sub">Place recorded presidential and legislative election results side by side, then explore each country's history and available local detail.</p></header>
<p>Presidential votes and legislative seats are separate measures. Dates, sources and electoral systems differ; first-round leaders may not win the election.</p>
<p id="cc-fallback" class="panel cc-method">Country selection and shared comparison links require JavaScript. All country records are shown below, with links to their sources and local results.</p>
<form class="cc-filter panel" id="cc-filter" hidden aria-label="Choose countries to compare">
<div><label for="cc-first">First country</label><select id="cc-first"><option value="">All countries</option>{options}</select></div>
<div><label for="cc-second">Second country</label><select id="cc-second"><option value="">None selected</option>{options}</select></div>
<button type="reset">Show all countries</button>
<p id="cc-status" role="status" aria-live="polite"></p></form>
<details class="panel cc-method"><summary>Understand sources and limits</summary>
<p>Legislative cards show the largest reported group by seats won in the indexed election, not current chamber control. Partial renewals show both the seats contested and full chamber size; coalitions and electoral rules vary.</p>
<p>Presidential figures are the most recent indexed first or only rounds whose source and candidate totals meet this view's checks, not necessarily each country's most recent election. Dates and source coverage differ. A first-round leader is not necessarily the eventual winner.</p>
<p>Shares use the listed choices in each reconciled return, including unregistered candidates when included by the source; they are not turnout or all ballots cast. Electoral rules, candidate fields, and political conditions differ; a larger lead does not by itself mean broader support or a fairer election. Missing records are not zero.</p>
<p><a href="/coverage">See coverage and limitations</a> · <a href="/iberia">Explore Spain and Portugal</a></p></details>
<section id="cc-matrix" class="panel cc-matrix" hidden aria-labelledby="cc-matrix-title">
<h2 id="cc-matrix-title">Election snapshots side by side</h2>
<p>Presidential figures are first or only rounds and may not identify the eventual winner. Elections, electoral systems, and sources differ. See each country card below for source links and qualifications.</p>
<table role="table"><caption>Selected countries: presidential and legislative election snapshots</caption><thead role="rowgroup"><tr role="row"><th role="columnheader" scope="col">Election field</th><th role="columnheader" scope="col" id="cc-column-first"></th><th role="columnheader" scope="col" id="cc-column-second"></th></tr></thead><tbody role="rowgroup" id="cc-matrix-rows"></tbody></table>
</section>
<ul class="cc-grid">{cards}</ul>
<section class="panel cc-method"><h2>Beyond presidential ballots</h2><p>Countries without a directly elected president and Iberian parliamentary elections require different measures. Explore their profiles and coverage rather than treating those results as presidential votes.</p><p><a href="/iberia/esp">Spain</a> · <a href="/iberia/prt">Portugal</a> · <a href="/coverage">Full coverage ledger</a></p></section>'''
    (target / 'compare-countries.html').write_text(page_shell(
        'Compare countries · Election Atlas', 'Explore sourced election records across Latin America and the wider Spanish- and Portuguese-speaking world.',
        '/compare-countries', body, '<link rel="stylesheet" href="/cross-country-v1.css"><script defer src="/cross-country-v1.js"></script>'), encoding='utf-8')
    for asset in ('cross-country-v1.css', 'cross-country-v1.js'):
        (target / asset).write_text((Path(__file__).parent / asset).read_text(), encoding='utf-8')
