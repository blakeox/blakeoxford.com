"""Cross-check the scheduled roster, country navigation and calendar exports."""
import csv
import json
from pathlib import Path

managed = Path(__file__).resolve().parents[1]
target = managed / 'public'
route = '/countries/mex/state-contests-2027'
stem = target / route.lstrip('/')
data = json.loads(stem.with_suffix('.json').read_text(encoding='utf-8'))
assert (data['status'], data['polling_date'], data['country_code']) == ('scheduled', '2027-06-06', 'MEX')
assert data['totals'] == {'entities': 32, 'legislatures': 31, 'governorships': 17,
                          'relative_majority_seats': 664, 'proportional_representation_seats': 434}
rows = data['entities']
by_id = {row['entity_id']: row for row in rows}
assert len(rows) == len(by_id) == 32 and set(by_id) == set(range(1, 33))
comparison = json.loads((managed / 'comparison/mexico-ine.json').read_text(encoding='utf-8'))
for row in rows:
    i = row['entity_id']
    assert row['entity'].upper() == ('ESTADO DE MÉXICO' if i == 15 else comparison[str(i)]['2024']['name'])
    assert row['source_url'].startswith(data['sources']['state_cards'])
    assert 0 <= row['governorships'] <= 1
    assert all(row[k] >= 0 for k in ('relative_majority_seats', 'proportional_representation_seats'))
assert [row['entity_id'] for row in rows if not row['relative_majority_seats'] and not row['proportional_representation_seats']] == [5]
assert (by_id[9]['entity'], by_id[9]['governorships'], by_id[9]['relative_majority_seats'], by_id[9]['proportional_representation_seats']) == ('Ciudad de México', 0, 34, 32)
assert (by_id[15]['relative_majority_seats'], by_id[15]['proportional_representation_seats']) == (45, 30)
assert (by_id[19]['governorships'], by_id[19]['relative_majority_seats'], by_id[19]['proportional_representation_seats']) == (1, 26, 16)
with stem.with_suffix('.csv').open(encoding='utf-8', newline='') as source:
    exported = list(csv.DictReader(source))
assert exported == [{'polling_date': data['polling_date'], 'status': 'scheduled',
                     **{key: str(value) for key, value in row.items()}} for row in rows]
page = stem.with_suffix('.html').read_text(encoding='utf-8')
assert 'not election results' in page and '1,098 local legislative seats' in page
assert page.count('<tr id="state-') == 32
assert f'href="{route}.csv"' in page and f'href="{route}.json"' in page
assert f'href="{route}"' in (target / 'countries/mex.html').read_text(encoding='utf-8')
calendar = json.loads((target / 'upcoming.json').read_text(encoding='utf-8'))
events = [row for row in calendar['events'] if row['country_code'] == 'MEX' and row['date'] == data['polling_date']]
assert len(events) == 1
assert (events[0]['id'], events[0]['detail_url'], events[0]['confidence']) == ('mex-legislative-local', route, 'scheduled')
assert f'href="{route}">State contest roster</a>' in (target / 'upcoming.html').read_text(encoding='utf-8')
print('Mexico 2027: 32 INE entities, office controls, HTML, CSV, JSON and two entry points verified.')
