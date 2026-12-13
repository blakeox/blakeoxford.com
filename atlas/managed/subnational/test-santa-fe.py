"""Reconcile the compiled Santa Fe results and public exports."""
import csv
import json
from pathlib import Path

public = Path(__file__).resolve().parents[1] / 'public'
folder = public / 'countries/arg'
data = json.loads((folder / 'santa-fe-governors.json').read_text(encoding='utf-8'))
source_2015 = 'https://www.santafe.gov.ar/tribunalelectoral/wp-content/uploads/sites/84/2023/04/G000000.pdf#page=1'
controls = {'2007': (1641362, 133376, 16436, 1791174),
            '2011': (1705529, 41974, 77460, 1824963), '2015': (1840224, 65975, 63802, 1970001), '2019': (1762993, 76962, 83765, 1923720), '2023': (1765068, 87209, 67348, 1919625)}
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
archived = data['cycles']['2007']
assert archived['registered_province'] is None and archived['winning_list'] == '0501'
assert archived['province']['list_votes']['0501'] == 864524
assert archived['province']['list_votes']['0500'] == 688197
assert archived['province']['valid_source'] == 1774738
assert archived['departments']['LA CAPITAL']['source_sections'] == ['09', '10']
assert archived['departments']['ROSARIO']['source_sections'] == ['13', '15']
assert len({section for area in archived['departments'].values() for section in area['source_sections']}) == 21
assert set(archived['departments']) == set(data['cycles']['2019']['departments'])
early = data['cycles']['2011']
assert early['registered_province'] == 2437901 and early['registration_source'].endswith('#page=85')
assert early['winning_list'] == '9000'
assert early['province']['list_votes']['9000'] - early['province']['list_votes']['9006'] == 61437
assert early['departments']['LA CAPITAL']['source_sections'] == ['09', '10']
assert early['departments']['ROSARIO']['source_sections'] == ['13', '15']
assert sum(early['departments'][area]['list_votes']['9000'] for area in ('ROSARIO', 'LA CAPITAL')) == 376708
assert len({section for area in early['departments'].values() for section in area['source_sections']}) == 21
assert set(early['departments']) == set(data['cycles']['2019']['departments'])
rosario = data['cycles']['2023']['departments']['ROSARIO']
assert (rosario['affirmative'], rosario['valid_source'], rosario['cast']) == (636755, 655864, 684233)
with (folder / 'santa-fe-governors.csv').open(newline='', encoding='utf-8') as source:
    rows = list(csv.DictReader(source))
assert len(rows) == 485
assert sum(row['date'] == '2007-09-02' for row in rows) == 220
assert all(not row['registered'] for row in rows if row['date'] == '2007-09-02')
assert sum(row['date'] == '2011-07-24' for row in rows) == 120
assert {row['list_code'] for row in rows if row['date'] == '2011-07-24'} == set(early['lists'])
assert {row['source'] for row in rows if row['date'] == '2015-06-14'} == {source_2015}
assert [row['scope'] for row in rows if row['date'] == '2015-06-14'] == ['Province'] * 5
assert all('SAN CRISTOBAL' in cycle['departments'] for cycle in data['cycles'].values() if cycle['departments'])
assert {row['date'] for row in rows if row['area'] == 'San Cristóbal'} == {'2007-09-02', '2011-07-24', '2019-06-16', '2023-09-10'}
assert all(row['area'] != 'San Cristobal' for row in rows)
assert all(not row['registered'] for row in rows if row['scope'] == 'Department')
page = (folder / 'santa-fe-governors.html').read_text(encoding='utf-8')
assert f'href="{source_2015}">2015 definitive tally</a>' in page
assert page.count('<details class="gov-state"') == 19
assert 'id="san-cristobal"><summary><strong>San Cristóbal</strong>' in page
assert all(x in page for x in ('Hermes Binner', '864,524', '688,197', 'Antonio Bonfatti', '676,805', 'href="#rosario-votes"', 'id="rosario-votes"', 'Miguel Lifschitz', 'Omar Perotti', 'Maximiliano Pullaro', '2015 tally is province-only', 'Share of affirmative votes',
                               'id="rosario"', '636,755', 'aria-current="page"'))
assert 'href="/countries/arg/santa-fe-governors"' in folder.with_suffix('.html').read_text(encoding='utf-8')
print('Santa Fe: 2007 and 2011 source crosswalk, 2015 province-only, 76 department observations, all candidate and ballot totals, CSV, and profile navigation verified.')

historical = json.loads((folder / 'santa-fe-governors-2003.json').read_text(encoding='utf-8'))
assert historical['law_amendment'].endswith('04-12-2002ley12079.htm')
assert historical['voting_system'] == 'ley_de_lemas' and historical['elected_ticket'] == 'I:001'
p = historical['province']
assert p['lema_votes']['I'] == 721394 and p['lema_votes']['Y'] == 639440
assert p['ticket_votes']['I:001'] == 345744 and p['ticket_votes']['Y:030'] == 600249
assert (p['cast'], p['affirmative'], p['blank'], p['annulled']) == (1690747, 1415657, 254696, 20394)
assert sum(p['unattributed_lema_votes'].values()) == 2173
departments = historical['departments']
assert set(departments) == set(archived['departments'])
assert departments['BELGRANO']['lema_votes']['C'] == 242
for basis in ('lema_votes','ticket_votes','unattributed_lema_votes'):
    assert all(sum(row[basis].get(k,0) for row in departments.values()) == v for k,v in p[basis].items())
for row in (p, *departments.values()):
    assert row['affirmative'] == sum(row['lema_votes'].values())
    assert row['affirmative'] == sum(row['ticket_votes'].values()) + sum(row['unattributed_lema_votes'].values())
    assert row['cast'] == sum(row[k] for k in ('affirmative','blank','annulled'))
with (folder / 'santa-fe-governors-2003.csv').open(encoding='utf-8', newline='') as f:
    old = [r for r in csv.DictReader(f) if r['scope'] == 'Province']
assert sum(int(r['votes']) for r in old if r['basis'] == 'pooled_lema') == p['affirmative']
assert sum(int(r['votes']) for r in old if r['basis'] == 'direct_ticket') == p['affirmative'] - 2173
assert 'santa-fe-governors-2003' in page
html_2003 = (folder / 'santa-fe-governors-2003.html').read_text(encoding='utf-8')
assert all(x in html_2003 for x in ('Jorge Obeid', 'Hermes Binner', '721,394', '600,249', 'Belgrano'))
assert 'Law 12,079' in html_2003
print('Santa Fe 2003: separately reconciled ticket and lema votes, ballot categories and exports.')
