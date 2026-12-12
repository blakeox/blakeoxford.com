"""Check all three governor archive cycles and exact 2026 export parity."""
import csv
import json
from pathlib import Path
import re

from brazil_2026_states import AREAS
from governors import EXTRA_2026, FIELDS, cycle_route

public = Path(__file__).with_name('public')
base = public / cycle_route(2026).lstrip('/')
page = base.with_suffix('.html').read_text()
data = json.loads(base.with_suffix('.json').read_text())
assert (data['country'], data['year'], data['office']) == ('BRA', 2026, 'governor')
assert '21 contests decided in the first round and 6 by runoff' in page
assert {s['code'].lower() for s in data['states']} == set(AREAS.keys() - {'zz'})
assert len(data['states']) == 27
assert {s['code'] for s in data['states'] if len(s['rounds']) == 2} == set('AC AM DF ES RN TO'.split())
for year in (2018, 2022):
    existing = public / cycle_route(year).lstrip('/')
    assert f'href="{cycle_route(2026)}"' in existing.with_suffix('.html').read_text()
    assert f'href="{cycle_route(year)}"' in page
assert f'href="{cycle_route(2026)}.csv"' in page and f'href="{cycle_route(2026)}.json"' in page
expected = {}
for state in data['states']:
    code = state['code']
    assert f'id="state-{code}"' in page
    first, *runoff = state['rounds']
    final = state['rounds'][-1]
    if runoff:
        assert {c['candidate_id'] for c in first['candidates'] if c['result'] == '2º TURNO'} == {
            c['candidate_id'] for c in final['candidates']}
    assert sum(c['result'] == 'ELEITO' for r in state['rounds'] for c in r['candidates']) == 1
    assert final['candidates'][0]['result'] == 'ELEITO'
    for race in state['rounds']:
        valid = race['valid']
        assert sum(c['votes'] for c in race['candidates']) == valid
        assert race['cast'] == sum(race[k] for k in ('valid','blank','null','annulled','annulledUnderReview'))
        assert 0 < race['cast'] <= race['eligible'] and 0 <= race['technicalNullIncluded'] <= race['null']
        code_e = 6258 + race['round']
        slug = code.lower()
        url = f'https://resultados.tse.jus.br/oficial/ele2026/{code_e}/dados/{slug}/{slug}-c0003-e{code_e:06}-u.json'
        assert race['source'] == url and url in page
        assert re.fullmatch('[a-f0-9]{64}', race['sha256'])
        for c in race['candidates']:
            assert (code, str(race['round']), c['candidate_id']) not in expected
            expected[code, str(race['round']), c['candidate_id']] = (c['name'], c['party'], c['votes'], valid, url, race['sha256'], c['result'])
rn = next(s for s in data['states'] if s['code'] == 'RN')['rounds'][-1]
assert [c['votes'] for c in rn['candidates']] == [1073024, 1040399]
assert (rn['valid'], rn['cast']) == (2113423, 2229510)
with base.with_suffix('.csv').open(newline='') as f:
    reader = csv.DictReader(f)
    assert tuple(reader.fieldnames) == FIELDS + EXTRA_2026
    rows = list(reader)
assert len(rows) == len(expected) == 181
assert {(r['state_code'],r['round'],r['candidate_id']): (
    r['candidate'],r['party'],int(r['candidate_valid_votes']),int(r['valid']),r['source_url'],r['source_sha256'],r['official_status'])
        for r in rows} == expected
print('Brazil 2026 governor results: 27 contests, six runoffs, 181 candidate rows, official provenance and archive navigation verified.')
