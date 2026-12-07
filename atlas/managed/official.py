"""Apply certified national presidential records without modifying archive inputs."""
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
