"""Control official vote totals, seat allocation, downloads and profile entry."""
import csv
import json
from pathlib import Path

from nicaragua import load_councils, region_summary

public = Path(__file__).resolve().parents[1] / 'public'
folder = public / 'countries' / 'nic'
regions = load_councils()
for region, valid, a_fsln in (('RACCN', 112084, 100621), ('RACCS', 55798, 48315)):
    total, votes, seats = region_summary(regions[region])
    assert (total, votes['A-FSLN'], seats['A-FSLN'], sum(seats.values())) == (valid, a_fsln, 45, 45)
out = json.loads((folder / 'caribbean-councils.json').read_text())
assert out['status'] == 'official final'
assert out['overall'] == {'validVotes': 167882, 'aFslnVotes': 148936, 'aFslnSeats': 90}
assert all('YATAMA' not in row['votes'] for round_rows in regions.values() for row in round_rows)
with (folder / 'caribbean-councils.csv').open(newline='') as file:
    rows = list(csv.DictReader(file))
assert len(rows) == 150
assert sum(int(row['principal_seats']) for row in rows) == 90
assert '148,936 of 167,882' in (folder / 'caribbean-councils.html').read_text()
assert 'href="/countries/nic/caribbean-councils"' in (public / 'countries' / 'nic.html').read_text()
print('Nicaragua: 30 constituencies, official denominator and all 90 principal seats verified.')
