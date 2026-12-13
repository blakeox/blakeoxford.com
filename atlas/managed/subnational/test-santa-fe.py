"""Reconcile the compiled Santa Fe results and public exports."""
import csv
import json
from pathlib import Path

public = Path(__file__).resolve().parents[1] / 'public'
folder = public / 'countries/arg'
data = json.loads((folder / 'santa-fe-governors.json').read_text(encoding='utf-8'))
source_2015 = 'https://www.santafe.gov.ar/tribunalelectoral/wp-content/uploads/sites/84/2023/04/G000000.pdf#page=1'
controls = {'2015': (1840224, 65975, 63802, 1970001), '2019': (1762993, 76962, 83765, 1923720), '2023': (1765068, 87209, 67348, 1919625)}
assert data['conventions']['department_registered'] is None
assert len(data['cycles']['2019']['departments'].keys() & data['cycles']['2023']['departments'].keys()) == 19
for year, cycle in data['cycles'].items():
    province, areas = cycle['province'], cycle['departments']
    assert len(areas) == (0 if year == '2015' else 19)
    assert cycle['coverage'] == ('province_only' if year == '2015' else 'province_and_departments')
    assert (province['affirmative'], province['blank'], province['annulled'], province['cast']) == controls[year]
    for row in [province, *areas.values()]:
        assert set(row['list_votes']) == set(cycle['lists'])
        assert sum(row['list_votes'].values()) == row['affirmative']
        assert row['affirmative'] + row['blank'] == row['valid_source']
        assert row['valid_source'] + row['annulled'] == row['cast']
    if not areas:
        assert cycle['registered_province'] == 2580882
        assert province['list_votes'] == {'6': 584017, '5': 582521, '4': 558571, '8': 70429, '1': 44686}
        assert cycle['winning_list'] == '6' and province['list_votes']['6'] - province['list_votes']['5'] == 1496
        assert cycle['source_url'] == cycle['definitive_tally'] == source_2015
        continue
    for code, votes in province['list_votes'].items():
        assert votes == sum(row['list_votes'][code] for row in areas.values())
    for key in ('affirmative', 'blank', 'annulled', 'valid_source', 'cast'):
        assert province[key] == sum(row[key] for row in areas.values())
rosario = data['cycles']['2023']['departments']['ROSARIO']
assert (rosario['affirmative'], rosario['valid_source'], rosario['cast']) == (636755, 655864, 684233)
with (folder / 'santa-fe-governors.csv').open(newline='', encoding='utf-8') as source:
    rows = list(csv.DictReader(source))
assert len(rows) == 145
assert {row['source'] for row in rows if row['date'] == '2015-06-14'} == {source_2015}
assert [row['scope'] for row in rows if row['date'] == '2015-06-14'] == ['Province'] * 5
assert all('SAN CRISTOBAL' in cycle['departments'] for cycle in data['cycles'].values() if cycle['departments'])
assert {row['date'] for row in rows if row['area'] == 'San Cristóbal'} == {'2019-06-16', '2023-09-10'}
assert all(row['area'] != 'San Cristobal' for row in rows)
assert all(not row['registered'] for row in rows if row['scope'] == 'Department')
page = (folder / 'santa-fe-governors.html').read_text(encoding='utf-8')
assert f'href="{source_2015}">2015 definitive tally</a>' in page
assert page.count('<details class="gov-state"') == 19
assert 'id="san-cristobal"><summary><strong>San Cristóbal</strong>' in page
assert all(x in page for x in ('Miguel Lifschitz', 'Omar Perotti', 'Maximiliano Pullaro', '2015 tally is province-only', 'Share of affirmative votes',
                               'id="rosario"', '636,755', 'aria-current="page"'))
assert 'href="/countries/arg/santa-fe-governors"' in folder.with_suffix('.html').read_text(encoding='utf-8')
print('Santa Fe: 2015 province-only, 38 department observations, all candidate and ballot totals, CSV, and profile navigation verified.')
