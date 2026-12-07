"""Comparable election-time seat allocations with explicit scope and source."""
import json
from pathlib import Path

from history.seat_results import RESULTS, STATUSES, validate

HERE = Path(__file__).resolve().parents[1]


def summary(date, chamber, contested, chamber_size, groups, status, source, url, note=''):
    if (type(contested) is not int or type(chamber_size) is not int or
            not 0 < contested <= chamber_size or not groups or
            any(not name or type(seats) is not int or seats < 0 for name, seats in groups) or
            sum(seats for _, seats in groups) != contested):
        raise ValueError(f'Invalid legislative comparison: {date} {chamber}')
    highest = max(seats for _, seats in groups)
    return {'date': date, 'chamber': chamber, 'contested': contested, 'chamber_size': chamber_size,
            'leaders': [name for name, seats in groups if seats == highest], 'leader_seats': highest,
            'status': status, 'source': source, 'source_url': url, 'note': note}


def legislative_summaries(target):
    """Use only published complete seat allocations; do not infer vote shares."""
    target = Path(target)
    contests = json.loads((HERE / 'history' / 'congress.json').read_text(encoding='utf-8'))
    validate(contests)
    out = {}
    for code, entries in RESULTS.items():
        # Prefer the lower chamber only when the same date has multiple chambers.
        latest = max(entries, key=lambda item: (item['date'], item['chamber'] == 'lower'))
        out[code] = summary(latest['date'], latest['chamber_name'], latest['seats_at_stake'], latest['chamber_size'],
                            [(row['party'], row['seats_won']) for row in latest['party_seats']],
                            STATUSES[latest['result_status']], latest['source'], latest['source_url'], latest['note'])
    world = {
        'AGO': ('ago-2022.json', 'National Assembly', 'source', 'National Electoral Commission'),
        'CPV': ('cpv-2026.json', 'National Assembly', 'context', 'Election commission seat announcement'),
        'TLS': ('tls-2023.json', 'National Parliament', 'source', 'Court of Appeal official gazette'),
        'GNB': ('gnb-2023.json', 'People’s National Assembly', 'gazette', 'Official gazette'),
        'STP': ('stp-2026.json', 'National Assembly', 'seat_source', 'Vitrina report of court announcement'),
    }
    for code, (filename, chamber, source_key, label) in world.items():
        data = json.loads((target / 'world' / filename).read_text(encoding='utf-8'))
        total = sum(p['seats'] for p in data['parties'])
        status = 'Reported seat allocation' if code == 'STP' else 'Official election allocation'
        note = ('Seat allocation reported by local press; the linked court notice lists votes, not seats.' if code == 'STP' else
                'The gazette lists elected groups, not every list that received votes.' if code == 'GNB' else '')
        out[code] = summary(data['date'], chamber, total, total,
                            [(p['name'], p['seats']) for p in data['parties']], status, label, data[source_key], note)
    moz = json.loads((target / 'world' / 'moz-2024.json').read_text(encoding='utf-8'))
    moz_groups = [(name, sum(d['seats'][i] for d in moz['constituencies'])) for i, name in enumerate(moz['parties'])]
    out['MOZ'] = summary(moz['date'], 'Assembly of the Republic', 250, 250, moz_groups,
                         'Court-validated election allocation', 'Constitutional Council', moz['source'],
                         'The allocation was contested; see the country profile for election observation context.')
    gnq_path = target / 'world' / 'gnq-2022.json'
    if gnq_path.is_file():
        gnq = json.loads(gnq_path.read_text(encoding='utf-8'))
        chamber = next(item for item in gnq['seat_results'] if item['office'] == 'Chamber of Deputies')
        out['GNQ'] = summary(gnq['date'], 'Chamber of Deputies', chamber['elected'], chamber['elected'],
                             [('PDGE and allies', chamber['pdge_allies'])], 'Official election allocation',
                             'Government publication of electoral board announcement', gnq['government_source'],
                             'The election was contested; see the country profile for context.')
    peers = json.loads((HERE / 'iberia' / 'peers.json').read_text(encoding='utf-8'))
    for slug in ('esp', 'prt'):
        peer = peers[slug]
        certified = [item for item in peer['elections'] if item['status'] == 'certified' and item.get('seats')]
        latest = max(certified, key=lambda item: item['date'])
        newer = any(item['date'] > latest['date'] for item in peer['elections'])
        note = 'A more recent indexed election is awaiting certification.' if newer else ''
        out[peer['iso3']] = summary(latest['date'], peer['chamber'], latest['total_seats'], latest['total_seats'],
                                    latest['seats'], 'Certified election allocation', latest['source']['label'],
                                    latest['source']['url'], note)
    return out
