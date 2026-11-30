"""Audited election allocations; do not infer continuity from a shared name."""
import json
from html import escape

# Each matched label is stable in the primary returns covering this pair.
# Do not automatically match new dates: party and alliance continuity needs review.
PAIRS = {
    'esp': {
        'dates': ('2019-11-10', '2023-07-23'),
        'matches': ('PP', 'Vox', 'EH Bildu', 'EAJ-PNV', 'BNG'),
        'note': (
            'No change is calculated for unreviewed or reconfigured groupings. '
            'For example, Unidas Podemos and allied lists are not equated with Sumar; '
            'the two profiles report PSOE and Junts with different labels or groupings.'
        ),
    },
    'prt': {
        'dates': ('2024-03-10', '2025-05-18'),
        'matches': ('PS', 'Chega', 'IL', 'Livre', 'BE', 'PAN'),
        'note': (
            'No change is calculated for AD and allied lists because their electoral '
            'composition varied, even though both tables use the same shorthand. '
            'CDU, a coalition, is also displayed separately, and lists appearing '
            'in only one allocation are not assumed to have a matching predecessor.'
        ),
    },
}


def comparison_data(slug, peer):
    spec = PAIRS[slug]
    elections = {item['date']: item for item in peer['elections']}
    old, new = [elections[when] for when in spec['dates']]
    assert old['date'] < new['date']
    for election in (old, new):
        labels = [name for name, _ in election['seats']]
        if (election['status'] != 'certified' or len(set(labels)) != len(labels)
            or sum(n for _, n in election['seats']) != election['total_seats']
            or any(type(n) is not int or n <= 0 for _, n in election['seats'])):
            raise ValueError(f'Invalid certified comparison for {slug}: {election["date"]}')

    def value(seats, total):
        return {'seats': seats, 'chamber_share_pct': round(seats / total * 100, 6)}

    old_seats, new_seats = dict(old['seats']), dict(new['seats'])
    matched = []
    for name in spec['matches']:
        a, b = old_seats[name], new_seats[name]
        delta = 100 * (b / new['total_seats'] - a / old['total_seats'])
        matched.append({
            'label': name,
            'earlier': value(a, old['total_seats']),
            'later': value(b, new['total_seats']),
            'seat_change': b - a,
            'chamber_share_change_pp': round(delta, 6),
        })
    matched.sort(key=lambda item: (-item['later']['seats'], item['label']))
    match_set = set(spec['matches'])
    unmatched = {
        election['date']: [
            {'label': name, **value(seats, election['total_seats'])}
            for name, seats in election['seats'] if name not in match_set
        ]
        for election in (old, new)
    }

    def metadata(election):
        return {key: election[key] for key in ('date', 'status', 'total_seats', 'source', 'grouping_source', 'note') if key in election}

    return {
        'scope': 'iberian_peer_comparison',
        'included_in_latin_america_totals': False,
        'country': peer['name'],
        'iso3': peer['iso3'],
        'chamber': peer['chamber'],
        'metric': 'allocated_seats_at_election',
        'earlier': metadata(old), 'later': metadata(new),
        'matched': matched, 'unmatched_by_date': unmatched,
        'match_note': spec['note'],
    }


def comparison_html(slug, data, page_shell, source_html, date_html, nav, assets):
    name = escape(data['country'])
    chamber = escape(data['chamber'])
    old, new = data['earlier'], data['later']

    def count_share(row):
        return f'{row["seats"]} <small>({row["chamber_share_pct"]:.2f}%)</small>'

    def delta(row):
        change = row['chamber_share_change_pp']
        share = f'{change:+.2f}' if round(change, 2) else '0.00'
        seats = f'{row["seat_change"]:+d}' if row['seat_change'] else '0'
        return f'{seats} <small>({share} pp)</small>'

    rows = ''.join(
        f'<tr><th scope="row">{escape(item["label"])}</th><td>{count_share(item["earlier"])}</td>'
        f'<td>{count_share(item["later"])}</td><td>{delta(item)}</td></tr>'
        for item in data['matched']
    )
    unmatched = ''.join(
        f'<section class="panel ib-entry"><h3>{date_html(election["date"])}</h3>'
        '<ul class="ib-unmatched-list">'
        + ''.join(f'<li><span>{escape(row["label"])}</span><span>{count_share(row)}</span></li>'
            for row in data['unmatched_by_date'][election['date']])
        + '</ul></section>'
        for election in (old, new)
    )
    sources = ''.join(
        f'<li>{date_html(election["date"])} · {source_html(election["source"])}'
        + (f' · {source_html(election["grouping_source"])}' if 'grouping_source' in election else '')
        + f'. {escape(election["note"])}</li>'
        for election in (old, new)
    )
    route = f'/iberia/{slug}/compare'
    body = f"""
<div class="ib-page ib-compare">
{nav}
<header class="ib-intro">
 <p class="eyebrow">Iberian peer · National legislative elections</p>
 <h1>Compare {name} elections</h1>
 <p class="sub">{chamber} · {date_html(old['date'])} to {date_html(new['date'])}</p>
 <p><a href="/iberia/{slug}">Back to {name} election profile</a></p>
</header>
<section class="panel ib-entry" aria-labelledby="ib-matched">
 <h2 id="ib-matched">Seats won by matched parties</h2>
 <p>Numbers show seats won and the share of all seats at each election ({old['total_seats']} and {new['total_seats']} seats). The change in share uses percentage points (pp).</p>
 <div class="ib-compare-scroll" tabindex="0" role="region" aria-label="Scrollable seat comparison">
  <table class="ib-compare-table"><caption>{chamber}: election seat allocations for matched parties</caption>
   <thead><tr><th scope="col">Party</th><th scope="col">{old['date'][:4]} seats</th>
   <th scope="col">{new['date'][:4]} seats</th><th scope="col">Change</th></tr></thead><tbody>{rows}</tbody>
  </table>
 </div>
</section>
<section aria-labelledby="ib-unmatched">
 <h2 id="ib-unmatched">Other parties and alliances</h2>
 <p>{escape(data['match_note'])}</p>
 <div class="ib-unmatched">{unmatched}</div>
</section>
<section class="panel ib-entry" aria-labelledby="ib-compare-method">
 <h2 id="ib-compare-method">Sources and method</h2>
 <p>This compares what each election allocated, not vote share, changes in caucus membership, or government control. Only the two certified contests shown are compared. No figures are included in Latin America totals.</p>
 <ul>{sources}</ul>
 <p><a href="{route}.json">Download comparison JSON</a></p>
</section>
</div>"""
    return page_shell(f'Compare {data["country"]} elections · Iberian peers',
                      f'Compare certified {data["chamber"]} seat allocations in {data["country"]}.',
                      route, body, assets)


def build_comparison(folder, slug, peer, page_shell, source_html, date_html, nav, assets):
    data = comparison_data(slug, peer)
    target = folder / slug
    target.mkdir(exist_ok=True)
    (target / 'compare.html').write_text(
        comparison_html(slug, data, page_shell, source_html, date_html, nav, assets), encoding='utf-8')
    (target / 'compare.json').write_text(json.dumps(data, ensure_ascii=False) + '\n', encoding='utf-8')
