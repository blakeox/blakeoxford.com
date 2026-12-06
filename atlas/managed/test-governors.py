"""Reconcile released rows and verify source, route and CSV match in the generated assets."""
import csv
import json
from pathlib import Path
from governors import FIELDS, cycle_route

base=Path(__file__).with_name('public')
# TSE first-round totalization release; cross-check the round count and exact jurisdictions.
# https://www.tse.jus.br/comunicacao/noticias/2018/Outubro/concluida-totalizacao-de-votos-do-1o-turno-das-eleicoes-2018
runoff_2018 = set('AM AP DF MG MS PA RS RO RN SE RR RJ SC SP'.split())
runoff_2022 = {s['code'] for s in json.loads((Path(__file__).with_name('governors-bra-2022.json')).read_text())['states'] if len(s['rounds'])==2}
assert len(runoff_2022)==12
for year, runoff_states in ((2018, runoff_2018), (2022, runoff_2022)):
    out=base / cycle_route(year).lstrip('/')
    data=json.loads(out.with_suffix('.json').read_text())
    page=out.with_suffix('.html').read_text()
    profile=(base/'countries/bra.html').read_text()
    assert data['country']=='BRA' and data['year']==year
    assert len(data['states'])==len({s['code'] for s in data['states']})==27
    assert sum(len(s['rounds'])==2 for s in data['states'])==len(runoff_states)
    assert '/countries/bra/governors' in profile
    assert f'href="{cycle_route(2022 if year == 2018 else 2018)}"' in page
    assert {s['code'] for s in data['states'] if len(s['rounds']) == 2} == runoff_states
    assert 'data-country-view="governors" href="/countries/bra/governors" aria-current="page"' in page
    assert 'not presidential votes by state' in page and 'state assemblies are not yet included' in page
    with out.with_suffix('.csv').open(newline='', encoding='utf-8') as handle:
        reader=csv.DictReader(handle)
        assert tuple(reader.fieldnames)==FIELDS + (('annulled_separately_tallied',) if year == 2018 else ())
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
            assert race['cast']==sum(race[k] for k in ('valid','blank','null','annulled','annulledUnderReview')) + race.get('annulledSeparatelyTallied', 0)
            is_final=race is state['rounds'][-1]
            assert [i for i,c in enumerate(race['candidates']) if c['result']=='ELEITO']==([0] if is_final else [])
            for c in race['candidates']:
                key=(state['code'],race['round'],c['number'])
                assert key not in expected
                expected[key]=(*[str(race[k]) for k in ('eligible','cast','valid','blank','null','annulled','annulledUnderReview')],
                               c['name'],c['party'],str(c['votes']),c['result'],
                               *([str(race.get('annulledSeparatelyTallied', 0))] if year == 2018 else []))
    assert len(rows)==len(expected)
    for row in rows:
        assert int(row['year'])==year
        key=(row['state_code'],int(row['round']),int(row['candidate_number']))
        assert tuple(row[k] for k in FIELDS[7:14]+FIELDS[15:]+(('annulled_separately_tallied',) if year == 2018 else ()))==expected.pop(key)
    assert not expected
    by_state = {state['code']: state for state in data['states']}
    if year == 2018:
        # TRE-DF published both round counts independently of TSE's downloadable files.
        assert by_state['BA']['rounds'][0]['annulledSeparatelyTallied']==746
        df = by_state['DF']['rounds']
        assert [r['candidates'][0]['votes'] for r in df] == [634008, 1042574]
        assert all(r['candidates'][0]['name'] == 'IBANEIS' for r in df)
    else:
        assert by_state['AC']['rounds'][0]['candidates'][0]['votes']==242100
        assert by_state['RR']['rounds'][0]['candidates'][0]['votes']==163167
print('Brazil 2018/2022 governor HTML, vote totals, country navigation and CSV/JSON parity passed.')
