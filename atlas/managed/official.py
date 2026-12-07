"""Apply certified election records without modifying archive inputs."""
from datetime import date
import json
from urllib.parse import urlparse


def apply_official_presidential(archive, inputs):
    for path in sorted(inputs.glob('*-presidential.json')):
        row = json.loads(path.read_text())
        code = row.pop('country')
        official = date.fromisoformat(row['date'])
        if (code not in archive or official.year != row['year']
                or row['status'] != 'certified'
                or date.fromisoformat(row['certifiedDate']) < official
                or urlparse(row['url']).scheme != 'https'):
            raise ValueError(f'Invalid provenance: {path.name}')
        if row['run'] or row['runDate']:
            raise ValueError(f'Runoffs need separate verified totals: {path.name}')
        den = row['validVotes']
        counts = [candidate[3] for candidate in row['first']]
        if (not counts or any(type(v) is not int or v <= 0 for v in counts)
                or sum(counts) != den or counts != sorted(counts, reverse=True)
                or row['ballotsCast'] < den
                or len({c[0] for c in row['first']}) != len(counts)
                or any(round(n * 100 / den, 3) != pct for _, _, pct, n in row['first'])):
            raise ValueError(f'Invalid counts or shares: {path.name}')
        history = archive[code]['pres']
        if any(e['date'] == row['date'] for e in history):
            raise ValueError(f'For corrections reconcile the earlier published row explicitly: {path.name}')
        history.append(row)
        history.sort(key=lambda e: e['date'])
    return archive


def apply_official_legislative(archive, inputs, geography):
    """Preserve archived elections; match certified provinces to existing map geometry."""
    import re
    import unicodedata
    from collections import Counter

    def key(label):
        return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD', label)
                      .encode('ascii', 'ignore').decode().lower())

    def require(condition, message):
        if not condition:
            raise ValueError(f'{path.name}: {message}')

    for path in sorted(inputs.glob('*-legislative.json')):
        row = json.loads(path.read_text())
        code = row['country']
        day = date.fromisoformat(row['date'])
        provinces, parties = row['provinces'], row['parties']
        require(code == 'CRI' and day == date(2026, 2, 1) and row['type'] == 'legislative'
                and row['status'] == 'certified' and row['geographyLevel'] == 'province'
                and len(provinces) == 7 and len(parties) == 24, 'unexpected scope')
        require(len(row['sources']) == 3 and all(
            (u := urlparse(s)).scheme == 'https' and u.netloc == 'www.tse.go.cr'
            for s in row['sources']), 'invalid sources')
        shapes = geography['districts'][code]
        national_votes, national_seats = Counter(), Counter()
        areas, province_results, seen = [], [], set()
        for p in provinces:
            matches = [i for i, shape in enumerate(shapes) if p['shapeKey'] in shape['n']]
            require(len(matches) == 1 and matches[0] not in seen
                    and key(p['name']) == p['shapeKey'], 'ambiguous province boundary')
            seen.add(matches[0])
            require(p['votes'].keys() == parties.keys()
                    and all(v is None or (type(v) is int and v >= 0) for v in p['votes'].values())
                    and all(k in parties and p['votes'][k] is not None and type(v) is int and v >= 0
                            for k, v in p['seats'].items()), 'invalid province results')
            votes = {k: v for k, v in p['votes'].items() if v is not None}
            require(sum(votes.values()) == p['validVotes'], 'province vote total mismatch')
            national_votes.update(votes)
            national_seats.update(p['seats'])
            areas.append([p['name'], '', sorted(votes.items(), key=lambda kv: (-kv[1], kv[0])),
                          '', matches[0]])
            province_results.append({'id': p['id'], 'validVotes': p['validVotes'],
                                     'seats': p['seats']})
        require(len({p['id'] for p in provinces}) == 7 and national_votes == row['nationalVotes']
                and sum(national_votes.values()) == row['validVotes'] == 2544626
                and national_seats == row['nationalSeats']
                and sum(national_seats.values()) == row['seatTotal'] == 57, 'national totals mismatch')
        history = archive[code]['leg']
        eid = 926001
        require(not any(e['id'] == eid or (e['year'], e['month']) == (day.year, day.month)
                        for e in history), 'duplicate election')
        history.append(dict(id=eid, year=day.year, month=day.month, date=day.isoformat(), status=row['status'],
                            certifiedDate='2026-03-23', src='Costa Rica TSE', url=row['sources'][0],
                            sources=row['sources'], geographyLevel=row['geographyLevel'],
                            areas=areas, omitted=0, parties=parties, validVotes=row['validVotes'],
                            seatTotal=row['seatTotal'], nationalVotes=row['nationalVotes'],
                            nationalSeats=row['nationalSeats'], provinceResults=province_results))
        history.sort(key=lambda e: (e['year'], e['month'], e['id']))
    return archive
