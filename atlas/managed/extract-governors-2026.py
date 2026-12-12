"""Normalize final official EA20 files for the 2026 Brazil governor races."""
import argparse
import hashlib
import json
from pathlib import Path

from brazil_2026_states import AREAS

RUNOFFS = {'ac', 'am', 'df', 'es', 'rn', 'to'}
SOURCE = 'https://dadosabertos.tse.jus.br/dataset/resultados-2026'
FIELDS = dict(cast='tv', valid='vv', blank='vb', null='tvn',
              annulled='van', annulledUnderReview='vansj', technicalNullIncluded='vnt')


def extract(root):
    states = []
    for area, name in AREAS.items():
        if area == 'zz':
            continue
        state = dict(code=area.upper(), name=name, rounds=[])
        for turn, code in ((1, 6259), (2, 6260)):
            if turn == 2 and area not in RUNOFFS:
                continue
            filename = f'{area}-c0003-e{code:06}-u.json'
            url = f'https://resultados.tse.jus.br/oficial/ele2026/{code}/dados/{area}/{filename}'
            raw = (root / filename).read_bytes()
            d = json.loads(raw)
            if (d['cdabr'], d['tpabr'], d['t'], d['ele'], d['f'], d['tf'], d['and'], d['s']['pst']) != (
                    area, 'uf', str(turn), str(code), 'o', 's', 'f', '100,00'):
                raise ValueError(f'Not a final official governor result: {filename}')
            office, = d['carg']
            if office['cd'] != '3' or int(d['v']['vsan']) != 0:
                raise ValueError(f'Wrong office or separately tallied ballots: {filename}')
            race = {name: int(d['v'][key]) for name, key in FIELDS.items()}
            race.update(round=turn, eligible=int(d['e']['esa']), source=url, sha256=hashlib.sha256(raw).hexdigest())
            if race['cast'] != int(d['e']['c']) or race['cast'] + int(d['e']['a']) != race['eligible']:
                raise ValueError(f'Electorate does not reconcile: {filename}')
            buckets = {'Válido': 0, 'Anulado': 0, 'Anulado sub judice': 0}
            candidates = []
            for group in office['agr']:
                for party in group['par']:
                    for c in party['cand']:
                        votes = int(c['vap'])
                        if votes < 0:
                            raise ValueError(f'Negative candidate count: {filename}')
                        buckets[c['dvt']] += votes
                        if c['dvt'] == 'Válido':
                            candidates.append(dict(candidate_id=c['sqcand'], number=c['n'], name=c['nmu'],
                                                   party=party['sg'], votes=votes, result=c['st'].upper()))
            if (list(buckets.values()) != [race['valid'], race['annulled'], race['annulledUnderReview']] or
                    race['cast'] != sum(race[k] for k in ('valid','blank','null','annulled','annulledUnderReview')) or
                    not 0 <= race['technicalNullIncluded'] <= race['null']):
                raise ValueError(f'Ballots do not reconcile: {filename}')
            race['candidates'] = sorted(candidates, key=lambda c: (-c['votes'], c['candidate_id']))
            if len({c['candidate_id'] for c in candidates}) != len(candidates):
                raise ValueError(f'Duplicate candidate: {filename}')
            state['rounds'].append(race)
        first, *runoff = state['rounds']
        if runoff:
            finalists = {c['candidate_id'] for c in first['candidates'] if c['result'] == '2º TURNO'}
            if len(finalists) != 2 or finalists != {c['candidate_id'] for c in runoff[0]['candidates']}:
                raise ValueError(f'Finalists do not reconcile: {area}')
        if (sum(c['result'] == 'ELEITO' for r in state['rounds'] for c in r['candidates']) != 1 or
                state['rounds'][-1]['candidates'][0]['result'] != 'ELEITO'):
            raise ValueError(f'Winner does not reconcile: {area}')
        states.append(state)
    return dict(country='BRA', office='governor', year=2026, firstRoundDate='2026-10-04',
                runoffDate='2026-10-25', sourcePage=SOURCE, states=states)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    data = extract(args.raw)
    prefix = json.dumps({k: v for k, v in data.items() if k != 'states'}, ensure_ascii=False)[:-1]
    args.output.write_text(prefix + ', "states": [\n' +
                          ',\n'.join('  ' + json.dumps(s, ensure_ascii=False, separators=(',', ':')) for s in data['states']) +
                          '\n]}\n', encoding='utf-8')
