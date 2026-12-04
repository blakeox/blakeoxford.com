"""Reconcile released rows and verify source, route and CSV match in the generated assets."""
import csv
import json
from pathlib import Path
from governors import FIELDS, ROUTE

base=Path(__file__).with_name('public')
out=base / ROUTE.lstrip('/')
data=json.loads(out.with_suffix('.json').read_text())
page=out.with_suffix('.html').read_text()
profile=(base/'countries/bra.html').read_text()
assert data['country']=='BRA' and data['year']==2022
assert len(data['states'])==len({s['code'] for s in data['states']})==27
assert sum(len(s['rounds'])==2 for s in data['states'])==12
assert '/countries/bra/governors' in profile
assert 'data-country-view="governors" href="/countries/bra/governors" aria-current="page"' in page
assert 'not presidential votes by state' in page and 'state assemblies are not yet included' in page
with out.with_suffix('.csv').open(newline='', encoding='utf-8') as handle:
    reader=csv.DictReader(handle)
    assert tuple(reader.fieldnames)==FIELDS
    rows=list(reader)
expected={}
for state in data['states']:
    assert f'id="state-{state["code"]}"' in page
    final = state['rounds'][-1]
    assert final['candidates'][0]['votes'] * 2 > final['valid']
    if len(state['rounds'])==2:
        runners = {c['number'] for c in state['rounds'][0]['candidates'] if c['result']=='2º TURNO'}
        assert len(runners)==2
        assert runners=={c['number'] for c in final['candidates'] if c['votes']}
    for race in state['rounds']:
        v=[c['votes'] for c in race['candidates']]
        assert sum(v)==race['valid'] and v==sorted(v,reverse=True)
        assert 0 < race['cast'] <= race['eligible']
        assert race['cast']==sum(race[k] for k in ('valid','blank','null','annulled','annulledUnderReview'))
        is_final=race is state['rounds'][-1]
        assert [i for i,c in enumerate(race['candidates']) if c['result']=='ELEITO']==([0] if is_final else [])
        for c in race['candidates']:
            key=(state['code'],race['round'],c['number'])
            assert key not in expected
            expected[key]=(*[str(race[k]) for k in ('eligible','cast','valid','blank','null','annulled','annulledUnderReview')],
                           c['name'],c['party'],str(c['votes']),c['result'])
assert len(rows)==len(expected)
for row in rows:
    key=(row['state_code'],int(row['round']),int(row['candidate_number']))
    assert tuple(row[k] for k in FIELDS[7:14]+FIELDS[15:])==expected.pop(key)
assert not expected
assert next(s for s in data['states'] if s['code']=='AC')['rounds'][0]['candidates'][0]['votes']==242100
assert next(s for s in data['states'] if s['code']=='RR')['rounds'][0]['candidates'][0]['votes']==163167
print('Brazil 2022 governor HTML, vote totals, country navigation and CSV/JSON parity passed.')
