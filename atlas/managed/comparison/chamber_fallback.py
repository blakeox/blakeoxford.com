"""Compare verified national seats where direct presidential comparisons do not apply."""
from datetime import date
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

SEATS = Path(__file__).resolve().parents[1] / 'history' / 'congress-seats.json'
CASES = {
    'BLZ': {
        'name': 'Belize', 'dates': ('2020-11-11', '2025-03-12'), 'chamber': 'lower',
        'matches': ('People’s United Party (PUP)', 'United Democratic Party (UDP)'),
        'rule_note': 'These elections returned 31 House members. The appointed Senate is excluded; Belize is a parliamentary monarchy, not a presidential system.',
        'rules_source': 'https://www.nationalassembly.gov.bz/wp-content/uploads/2023/09/Constitution-of-Belize-as-of-7-Nov.-2022.pdf',
        'match_note': 'The 2025 party totals include two uncontested PUP divisions. UDP is treated as one party, as in the Atlas allocation tables. The 2025 returns distinguish two UDP factions.',
    },
    'GUY': {
        'name': 'Guyana', 'dates': ('2020-03-02', '2025-09-01'), 'chamber': 'unicameral',
        'matches': ('People’s Progressive Party/Civic (PPP/C)',),
        'rule_note': 'Both elections returned 65 National Assembly seats through 25 geographic seats and 40 national top-up seats. The same party-list ballot also determines the presidency; this table compares legislative seats, not presidential vote share.',
        'rules_source': 'https://www.parliament.gov.gy/parliamentcorner/detail',
        'match_note': 'APNU’s 2025 list is not compared with the earlier APNU+AFC joint list. The other new or differently grouped lists are shown separately.',
    },
    'SUR': {
        'name': 'Suriname', 'dates': ('2020-05-25', '2025-05-25'), 'chamber': 'unicameral',
        'matches': (
            'Nationale Democratische Partij (NDP)', 'Vooruitstrevende Hervormings Partij (VHP)',
            'Algemene Bevrijdings- en Ontwikkelingspartij (ABOP)', 'Nationale Partij Suriname (NPS)',
            'Pertjajah Luhur (PL)', 'Broederschap en Eenheid in de Politiek (BEP)',
        ),
        'rule_note': 'Suriname moved from district allocation in 2020 to nationwide proportional allocation in 2025. Both elections returned 51 members. Changes in seat shares can reflect the new allocation rules, not just how voters voted. The National Assembly elects the president separately.',
        'rules_source': 'https://verkiezingen.gov.sr/actualiteit/biza-houdt-infosessie-verkiezingen-voor-de-media',
        'match_note': 'Only the same documented parties are matched. A20 is listed separately because the archived 2020 allocation does not establish a comparable entry.',
    },
}

# Registry values may refer to a sole chamber with the legacy 'lower' key.
def chamber_type(value, expected):
    return 'unicameral' if expected == 'unicameral' and value == 'lower' else value


def comparison_data(code, registry):
    case = CASES[code]
    old_date, new_date = case['dates']
    by_date = {}
    for row in registry.get(code, ()):
        if (row['date'] in case['dates'] and row['result_status'] == 'official_allocation'
            and chamber_type(row['chamber'], case['chamber']) == case['chamber']):
            if row['date'] in by_date:
                raise ValueError(f'{code} {row["date"]}: multiple matching official allocations')
            by_date[row['date']] = row
    if len(by_date) != 2:
        return None
    earlier, later = by_date[old_date], by_date[new_date]
    if not earlier['chamber_name'] == later['chamber_name']:
        raise ValueError(f'{code}: chamber names differ')
    if earlier['seats_at_stake'] != earlier['chamber_size'] or later['seats_at_stake'] != later['chamber_size']:
        raise ValueError(f'{code}: partial renewal is not comparable to a full chamber')
    for row in (earlier, later):
        parties = row['party_seats']
        source = urlsplit(row['source_url'])
        if (type(row['chamber_size']) is not int or row['chamber_size'] <= 0
            or any(type(item['seats_won']) is not int or item['seats_won'] <= 0 for item in parties)
            or sum(item['seats_won'] for item in parties) != row['chamber_size']
            or len({item['party'] for item in parties}) != len(parties)
            or not row['source'].strip() or source.scheme != 'https' or not source.hostname):
            raise ValueError(f'{code} {row["date"]}: invalid official allocation')

    def seat_value(n, size):
        return {'seats_won': n, 'chamber_share_pct': round(n / size * 100, 6)}

    a, b = [{p['party']: p['seats_won'] for p in row['party_seats']} for row in (earlier, later)]
    if not set(case['matches']).issubset(a.keys() & b.keys()):
        raise ValueError(f'{code}: audited party match is missing from an official allocation')
    rows = []
    for party in case['matches']:
        old, new = a[party], b[party]
        share_change = 100 * (new / later['chamber_size'] - old / earlier['chamber_size'])
        rows.append({
            'party': party, 'earlier': seat_value(old, earlier['chamber_size']),
            'later': seat_value(new, later['chamber_size']),
            'seat_change': new - old, 'chamber_share_change_pp': round(share_change, 6),
        })
    rows.sort(key=lambda item: (-item['later']['seats_won'], item['party']))
    unmatched = {
        row['date']: [{'party': item['party'], **seat_value(item['seats_won'], row['chamber_size'])}
            for item in row['party_seats'] if item['party'] not in case['matches']]
        for row in (earlier, later)
    }
    return {
        'scope': 'official_national_legislative_comparison', 'code': code, 'country': case['name'],
        'chamber': case['chamber'], 'chamber_name': later['chamber_name'],
        'earlier': earlier, 'later': later, 'matched': rows, 'unmatched_by_date': unmatched,
        'rules_note': case['rule_note'], 'rules_source': case['rules_source'], 'match_note': case['match_note'],
    }


def draw(slug, data, page_shell, nav, assets):
    name, chamber = escape(data['country']), escape(data['chamber_name'])
    old, new = data['earlier'], data['later']
    route = f'/compare/{slug}/congress'

    def when(row):
        raw = row['date']
        stamp = date.fromisoformat(raw)
        return f'<time datetime="{raw}">{stamp.day} {stamp:%b %Y}</time>'

    def count_share(item):
        return f'{item["seats_won"]}<br><small>{item["chamber_share_pct"]:.2f}%</small>'

    def delta(item):
        seats = item['seat_change']
        share = item['chamber_share_change_pp']
        seat_text = f'{seats:+d}' if seats else '0'
        share_text = f'{share:+.2f}' if round(share, 2) else '0.00'
        return f'{seat_text}<br><small>{share_text} pp</small>'

    rows = ''.join(
        f'<tr><th scope="row">{escape(item["party"])}</th>'
        f'<td>{count_share(item["earlier"])}</td><td>{count_share(item["later"])}</td>'
        f'<td>{delta(item)}</td></tr>'
        for item in data['matched']
    )
    unmatched = ''.join(
        f'<div><h3>{when(row)}</h3><ul>'
        + ''.join(f'<li><span>{escape(item["party"])}</span><span>{count_share(item)}</span></li>'
            for item in data['unmatched_by_date'][row['date']])
        + '</ul></div>' for row in (old, new)
    ) if any(data['unmatched_by_date'].values()) else ''
    sources = ''.join(
        f'<li>{when(row)}: <a href="{escape(row["source_url"], quote=True)}">{escape(row["source"])}</a>. '
        f'{escape(row["note"])}</li>' for row in (old, new)
    )
    body = f"""
<nav class="bo-drill-trail" aria-label="Breadcrumb"><a href="/countries">Countries</a>
<a href="/countries/{slug}">{name}</a><a href="/compare/{slug}">Compare</a><span aria-current="page">Congress</span></nav>
<header><p class="eyebrow">{name} · National legislative elections</p>
<h1>Compare legislative elections in {name}</h1>
<p class="sub">{chamber} · {when(old)} to {when(new)}</p>
<p class="cmp-notice">{escape(data['rules_note'])} <a href="{escape(data['rules_source'], quote=True)}">Rules and institutions</a>.</p></header>
{nav}
<section class="panel cmp-table" aria-labelledby="chamber-match">
<h2 id="chamber-match">Seat changes for matched parties</h2>
<p>Each cell shows seats won and share of all seats in that election ({old['chamber_size']} and {new['chamber_size']} seats). Share changes are in percentage points (pp).</p>
<div class="cmp-scroll" tabindex="0" role="region" aria-label="Scrollable seat comparison">
<table><caption>{chamber}: national seat allocations for matched parties</caption>
<thead><tr><th scope="col">Party</th><th scope="col">{old['date'][:4]}</th><th scope="col">{new['date'][:4]}</th>
<th scope="col">Change</th></tr></thead><tbody>{rows}</tbody></table></div></section>
<section class="panel cmp-district" aria-labelledby="chamber-unmatched"><h2 id="chamber-unmatched">Comparability</h2>
<p>{escape(data['match_note'])}</p>{'<div class="cmp-years">' + unmatched + '</div>' if unmatched else ''}</section>
<section class="panel cmp-method" aria-labelledby="chamber-sources"><h2 id="chamber-sources">Sources and method</h2>
<p>These are seats awarded at the election, not vote shares, later membership, or control of government.</p><ul>{sources}</ul>
<p><a href="{route}.json">Download comparison JSON</a> · <a href="/timelines/{slug}/congress">All congressional election records</a></p></section>
"""
    return page_shell(f'Compare legislative elections in {data["country"]} · Election Atlas',
                      f'Compare official {data["chamber_name"]} seat allocations.', route, body,
                      '<link rel="stylesheet" href="/compare-v1.css">' + assets)


def build_chamber_fallbacks(target, page_shell, country_views=None, view_assets=''):
    registry = json.loads(SEATS.read_text(encoding='utf-8'))
    built = set()
    for code, case in CASES.items():
        data = comparison_data(code, registry)
        if data is None:
            continue
        slug = code.lower()
        folder = target / 'compare' / slug
        folder.mkdir(parents=True, exist_ok=True)
        nav = country_views(code, case['name'], 'compare') if country_views else ''
        (folder / 'congress.html').write_text(draw(slug, data, page_shell, nav, view_assets), encoding='utf-8')
        (folder / 'congress.json').write_text(json.dumps(data, ensure_ascii=False) + '\n', encoding='utf-8')
        built.add(slug)
    return built
