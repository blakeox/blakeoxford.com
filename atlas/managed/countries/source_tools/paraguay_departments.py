"""Rebuild Paraguay department returns from separately pinned TSJE-derived snapshots."""
import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path

PIN = '384524d803662173d271a502832248849914e3c5'
MIRROR = f'https://github.com/luchobenitez/kalaguichi/tree/{PIN}/datos/generales'
DATASET = 'https://www.datos.gov.py/dataset/resultados-de-las-elecciones-municipales-y-generales-1996-2023-por-distrito'
SIGNED_RETURN = 'https://silpy.congreso.gov.py/web/descarga/informetecnicojuridico-102394?preview='
SOURCE = {
    2018: ('2018-04-22', '5', '6', '1ad6f1482d375dc12285b8171b5dfc165e491c46ad5a6b13f4f9a0af1f078276',
           '7c30c8dc7e12b2f5539f7d163da8c3ce779ce1e249ebcdc17801e72750c214c9'),
    2023: ('2023-04-30', '4', '5', 'e518cfb7294358ddf5acc04a30035091b280596a9f2da7ed385633177a649399',
           '675c0e3fa788ecc7ad379fe9099bec3b7f9a15d20b44404fcb0c4fa71c14490d'),
}

def checked_file(path, expected):
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f'Unexpected digest for {path.name}')
    return json.loads(raw)


def totals_and_lists(districts, code):
    votes, counts, labels = Counter(), Counter(), {}
    for district in districts:
        row = district['cargos'][code]
        votes.update(row['votos'])
        for source, public in [('votos_listas', 'valid'), ('blancos', 'blank'),
                               ('nulos', 'invalid'), ('emitidos', 'cast')]:
            counts[public] += row[source]
        for key, value in row['listas'].items():
            label = (value['numLista'], value['nombre'])
            if key in labels and labels[key] != label:
                raise ValueError(f'Inconsistent office-specific label: {key}')
            labels[key] = label
    if (sum(votes.values()) != counts['valid']
            or sum(counts[k] for k in ('valid', 'blank', 'invalid')) != counts['cast']
            or set(votes) - labels.keys()):
        raise ValueError('List votes and ballots do not reconcile')
    return votes, dict(counts), labels


def dhondt(votes, seats):
    ranks = sorted(((Fraction(v, n), k) for k, v in votes.items()
                    for n in range(1, seats + 1)), reverse=True)
    if ranks[seats - 1][0] == ranks[seats][0] and ranks[seats - 1][1] != ranks[seats][1]:
        raise ValueError('A tie crosses the final seat; consult the election authority')
    return dict(Counter(k for _, k in ranks[:seats]))


def extract(directory):
    contests = []
    for year, (date, governor, board, returns_hash, roster_hash) in SOURCE.items():
        returns = checked_file(directory / f'{year}-distritos.json', returns_hash)
        roster = checked_file(directory / f'{year}-electos.json', roster_hash)
        if roster['campos'][:8] != ['cargo', 'ambito', 'clave', 'sigla', 'numLista', 'orden', 'titular', 'persona']:
            raise ValueError('Unexpected elected roster schema')
        departments = [r for r in returns['departamentos'] if r['codigo'] != 0]
        if sorted(d['codigo'] for d in departments) != list(range(1, 18)):
            raise ValueError('Unexpected department scope')
        for dep in departments:
            key = dep['codigo']
            districts = [d for d in returns['distritos'] if d['departamento'] == key]
            if len(districts) != dep['distritos']:
                raise ValueError(f'District count did not reconcile: {date}/{key}')
            for office, code in [('governor', governor), ('board', board)]:
                votes, counts, labels = totals_and_lists(districts, code)
                elected = [r for r in roster['filas'] if r[0] == code and r[1] == 'departamento'
                           and r[2] == str(key) and r[6]]
                seats = dict(Counter(r[3] for r in elected))
                winner = None
                if office == 'governor':
                    if len(elected) != 1 or max(votes.values()) != votes[elected[0][3]]:
                        raise ValueError(f'Governor plurality disagrees with elected roster: {date}/{key}')
                    winner = elected[0][7]
                else:
                    allocation = dep['bancas'][code]
                    if seats != allocation['reparto'] or seats != dhondt(votes, allocation['total']):
                        raise ValueError(f'Board awards did not reconcile: {date}/{key}')
                lists = [{'id': k, 'number': labels[k][0], 'name': labels[k][1],
                          'votes': v, 'seats': seats.get(k, 0)}
                         for k, v in sorted(votes.items(), key=lambda item: (-item[1], item[0]))]
                contests.append({'date': date, 'department_id': key, 'department': dep['nombre'],
                                 'office': office, 'elected_governor': winner, **counts, 'lists': lists})
    if len(contests) != 68:
        raise ValueError('Expected 68 contests')
    return contests


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_directory', type=Path, help='Directory containing YYYY-distritos.json and YYYY-electos.json')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    records = extract(args.source_directory)
    args.output.write_text('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':'))
                                                for r in records) + '\n]\n', encoding='utf-8')


if __name__ == '__main__':
    main()

