"""Check published Chile results and the geographic hierarchy."""
import csv
import json
from collections import Counter
from pathlib import Path

public = Path(__file__).parent / 'public'
page = public / 'countries/chl'
data = json.loads((page / 'runoffs.json').read_text(encoding='utf-8'))
old, new = data['cycles']
assert old['date'] == '2021-12-19' and new['date'] == '2025-12-14'
assert old['areas'].keys() == new['areas'].keys()
assert old['areas']['national']['totals'] == [4621231, 3650662, 68616, 23972, 8364481, 15030974]
assert new['areas']['national']['totals'] == [5222558, 7263236, 783816, 165344, 13434954, 15779102]
assert old['areas']['c756']['totals'] == [6024, 3470, 68, 26, 9588, 22672]
assert new['areas']['c756']['totals'] == [7511, 8488, 1151, 252, 17402, 24339]
for cycle in (old, new):
    areas = cycle['areas']
    assert Counter(a['level'] for a in areas.values()) == {
        'national': 1, 'abroad': 1, 'region': 16, 'province': 56, 'commune': 346}
    for key, area in areas.items():
        opponent, kast, null, blank, cast, registered = area['totals']
        assert opponent + kast + null + blank == cast <= registered
        if area['level'] == 'commune':
            continue
        if area['level'] == 'national':
            parts = [a for a in areas.values() if a['level'] in ('region', 'abroad')]
        elif area['level'] == 'region':
            parts = [a for a in areas.values() if a['level'] == 'province' and a['region'] == area['region']]
        elif area['level'] == 'province':
            parts = [a for a in areas.values() if a['level'] == 'commune' and a['province'] == area['province']]
        else:
            continue
        assert [sum(v) for v in zip(*(a['totals'] for a in parts), strict=True)] == area['totals'], key

markup = (page / 'runoffs.html').read_text(encoding='utf-8')
assert '<h2>Spotlight: Natales, Magallanes</h2>' in markup
assert '53.05%' in markup and '71.50%' in markup
assert markup.count('id="c756"') == 1
assert 'aria-current="page"' in markup
assert '/countries/chl/runoffs' in (public / 'countries/chl.html').read_text(encoding='utf-8')
with (page / 'runoffs.csv').open(encoding='utf-8', newline='') as file:
    entries = list(csv.DictReader(file))
assert len(entries) == 840
assert len({(r['date'], r['geography_id']) for r in entries}) == len(entries)
print('Chile runoff coverage, official totals, geographic rollups, navigation and exports passed')
