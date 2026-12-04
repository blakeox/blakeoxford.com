"""Office, coverage and rendered-output controls after prepare.py."""
import csv
import json
from collections import Counter
from pathlib import Path

from uruguay import validate

public = Path(__file__).resolve().parents[1] / 'public'
folder = public / 'countries' / 'ury'
data = json.loads((folder / 'departments.json').read_text())
rows = validate(data)

before = Counter()
after = Counter()
changes = set()
for dept in rows:
    a, b = dept['cycles']
    before.update(a['boardSeats'])
    after.update(b['boardSeats'])
    if max(a['executiveVotes'], key=a['executiveVotes'].get) != max(b['executiveVotes'], key=b['executiveVotes'].get):
        changes.add(dept['name'])
assert sum(before.values()) == sum(after.values()) == 589
assert [sum(x["cycles"][1][key] for x in rows) for key in ("valid", "cast", "eligible")] == [2097187, 2366874, 2724184]
assert changes == {'Lavalleja', 'Río Negro', 'Salto'}
assert [sum(x['cycles'][0][key] for x in rows) for key in ('valid', 'cast', 'eligible')] == [2102430, 2353442, 2729837]
assert next(x for x in rows if x['name'] == 'Soriano')['cycles'][1]['boardSeats'] == {
    'Frente Amplio': 11, 'Partido Nacional': 16, 'Partido Colorado': 4
}

with (folder / 'departments.csv').open() as file:
    csv_rows = list(csv.DictReader(file))
assert {(r['date'], r['department'], r['office']) for r in csv_rows} == {
    (date, dept['name'], office) for date in data['dates'] for dept in rows for office in ('executive', 'board')
}
assert all(not r['seats'] if r['office'] == 'executive' else not r['votes'] for r in csv_rows)

html = (folder / 'departments.html').read_text()
assert html.count('<details id="dept-') == 19
assert 'data-country-view="departments" href="/countries/ury/departments" aria-current="page"' in html
assert 'href="/countries/ury/departments"' in (public / 'countries' / 'ury.html').read_text()
assert (public / 'uruguay-departments-v1.css').exists()
print('Uruguay: 19 departments, two cycles, 589 board seats per cycle, separate office exports.')
