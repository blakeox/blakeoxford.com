"""Verify the published Chile governor coverage and export parity."""
from collections import Counter
import csv
import json
from pathlib import Path

public = Path(__file__).parent / 'public'
page = public / 'countries/chl'
data = json.loads((page / 'governors.json').read_text(encoding='utf-8'))
races = data['contests']
assert data['scope'] == 'decisive rounds only'
assert {(x['year'], x['regionCode']) for x in races} == {(y,i) for y in (2021,2024) for i in range(1,17)}
assert len(races) == 32
assert Counter(r['year'] for r in races if r['round'] == 2) == {2021:13, 2024:11}
for r in races:
    votes = [x['votes'] for x in r['candidates']]
    assert votes == sorted(votes, reverse=True) and sum(votes) == r['valid']
    assert r['valid'] + r['blank'] + r['null'] == r['cast']
    assert (r['registered'] is None and r['year'] == 2021 and r['round'] == 1) or r['registered'] >= r['cast']
    assert votes[0] / r['valid'] >= (0.4 if r['round'] == 1 else 0.5)
    assert r['source']['url'].startswith('https://tribunalcalificador.cl/')
    assert len(r['source']['sha256']) == 64

lookup = {(r['year'], r['regionCode']): r for r in races}
assert lookup[2021,12]['candidates'][0]['votes'] == 24768
assert lookup[2024,12]['candidates'][0]['votes'] == 39170
assert lookup[2024,13]['candidates'][0]['votes'] == 2519371
with (page / 'governors.csv').open(encoding='utf-8', newline='') as f:
    rows = list(csv.DictReader(f))
for region, name in [(3, 'Miguel Vargas Correa'), (7, 'Francisco Pulgar Castillo'),
                     (8, 'Rodrigo Diaz Worner')]:
    candidate = next(c for c in lookup[2021,region]['candidates'] if c['name'] == name)
    assert candidate['pact'] == 'Independent'
    assert any(row['candidate'] == name and row['pact'] == 'Independent' for row in rows)
assert len(rows) == sum(len(r['candidates']) for r in races)
assert sum(row['elected'] == 'True' for row in rows) == 32
assert '/countries/chl/governors' in (public / 'countries/chl.html').read_text(encoding='utf-8')
assert (page / 'governors.html').read_text(encoding='utf-8').count('class="gov-state"') == 16
print('Chile governor coverage, decisive rounds, candidate totals, navigation and exports passed')
